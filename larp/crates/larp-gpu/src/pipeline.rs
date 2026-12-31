//! Pipeline states. Both descriptions start as on PC: the root signature,
//! then the shader stages (five for graphics, one for compute); streams
//! carry the rest of the graphics state as subobjects of the standard
//! types.
//!
//! Host pipelines are made on a pipeline's first draw, not at creation:
//! The title creates some 60,000 pipelines in its first 20
//! seconds and draws with a few dozen (decision 0007, step 3). Shader
//! containers are shared by content hash and translated once, on first
//! use (decision 0003).
//!
//! shortcut: only vertex plus pixel pipelines from streams and compute
//! pipelines get host pipelines; mesh, tessellation and geometry stages,
//! and the plain graphics description, keep their containers only. The 32-byte
//! packet after the header stays zero: titles only copy it inline, which
//! our null command-list limits keep from running.
#![allow(clippy::not_unsafe_ptr_arg_deref)]

use std::collections::HashMap;
use std::mem::offset_of;
use std::sync::{Arc, Mutex, OnceLock};

use crate::object::{self, E_INVALIDARG, HRESULT, Iid, Object, PIPELINE, Table, This, guid};
use crate::resource::PAGEABLE_IIDS;

const PIPELINE_IIDS: [Iid; 4] = [
    guid(
        0x765a30f3,
        0xf624,
        0x4c6f,
        [0xa8, 0x28, 0xac, 0xe9, 0x48, 0x62, 0x24, 0x45],
    ),
    PAGEABLE_IIDS[0],
    PAGEABLE_IIDS[1],
    PAGEABLE_IIDS[2],
];

#[repr(C)]
pub(crate) struct Bytecode {
    code: *const u8,
    size: usize,
}

#[repr(C)]
pub(crate) struct GraphicsHead {
    root: This,
    /// Vertex, pixel, domain, hull, geometry.
    stages: [Bytecode; 5],
}

#[repr(C)]
pub(crate) struct ComputeHead {
    root: This,
    stage: Bytecode,
}

/// A shader container a title passed, shared by every pipeline with the
/// same bytes.
pub(crate) struct Shader {
    pub(crate) stage: &'static str,
    /// The first 8 bytes of its BLAKE3, as logged.
    pub(crate) hash: String,
    /// Role of this compute shader in the non-RT ambient lighting fallback
    /// (`crate::ambient`), detected via its embedded debug PDB name.
    pub(crate) ambient: Option<crate::ambient::Role>,
    container: Vec<u8>,
    translated: OnceLock<Option<Translated>>,
    /// A pixel program's quad mask variant ([`Shader::quad_translated`]).
    quad: OnceLock<Option<Translated>>,
}

impl std::fmt::Debug for Shader {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{} {}", self.stage, self.hash)
    }
}

/// Every container seen, by full content hash.
static SHADERS: Mutex<Option<HashMap<[u8; 32], Arc<Shader>>>> = Mutex::new(None);

/// For the memory lines: containers kept and their bytes, translations
/// kept and the bytes of their host code.
static KEPT: [std::sync::atomic::AtomicU64; 4] = [const { std::sync::atomic::AtomicU64::new(0) }; 4];

/// What the shader table keeps in memory: containers and their bytes,
/// translations and their bytes.
#[cfg_attr(not(feature = "diagnostics"), allow(dead_code))]
pub(crate) fn kept() -> [u64; 4] {
    use std::sync::atomic::Ordering::Relaxed;
    [
        KEPT[0].load(Relaxed),
        KEPT[1].load(Relaxed),
        KEPT[2].load(Relaxed),
        KEPT[3].load(Relaxed),
    ]
}

pub(crate) fn take_cache_only<K: Eq + std::hash::Hash, V>(
    map: &mut HashMap<K, Arc<V>>, limit: usize,
) -> Vec<Arc<V>> {
    map.extract_if(|_, value| Arc::strong_count(value) == 1)
        .take(limit)
        .map(|(_, value)| value)
        .collect()
}

fn take_old_cache<K: Eq + std::hash::Hash + Ord + Clone, V>(
    map: &mut HashMap<K, Arc<V>>, limit: usize, frame: u64, idle: u64, last: impl Fn(&V) -> u64,
) -> Vec<Arc<V>> {
    if limit == 0 {
        return Vec::new();
    }
    let mut oldest = std::collections::BinaryHeap::new();
    for (key, value) in &*map {
        if Arc::strong_count(value) != 1 {
            continue;
        }
        let used = last(value);
        if used != 0 && frame.saturating_sub(used) < idle {
            continue;
        }
        let candidate = (used, key);
        if oldest.len() < limit {
            oldest.push(candidate);
        } else if oldest.peek().is_some_and(|newest| candidate < *newest) {
            oldest.pop();
            oldest.push(candidate);
        }
    }
    let keys: Vec<K> = oldest.into_iter().map(|(_, key)| (*key).clone()).collect();
    keys.into_iter().filter_map(|key| map.remove(&key)).collect()
}

#[test]
fn pressure_pipeline_eviction_prefers_oldest_and_keeps_live_or_recent_entries() {
    let active = Arc::new(0);
    let mut map = HashMap::from([(0, active.clone()), (1, Arc::new(5)), (2, Arc::new(0)), (3, Arc::new(100)), (4, Arc::new(999))]);
    let removed = take_old_cache(&mut map, 2, 1000, 200, |n| *n);
    assert_eq!(removed.len(), 2);
    assert!(!map.contains_key(&1) && !map.contains_key(&2));
    assert!(map.contains_key(&0) && map.contains_key(&3) && map.contains_key(&4));
}

#[test]
fn cache_reclaim_is_bounded_and_preserves_live_references() {
    let active = Arc::new(9);
    let mut map = HashMap::from([(0, active.clone())]);
    for i in 1..=1024 {
        map.insert(i, Arc::new(i));
    }
    let removed = take_cache_only(&mut map, 128);
    assert_eq!(removed.len(), 128);
    assert_eq!(map.len(), 897);
    assert!(Arc::ptr_eq(map.get(&0).unwrap(), &active));
    for _ in 0..16 {
        drop(take_cache_only(&mut map, 128));
    }
    assert_eq!(map.len(), 1);
    drop(active);
    assert_eq!(take_cache_only(&mut map, 128).len(), 1);
    assert!(map.is_empty());
}

fn trim_shaders(limit: usize) -> usize {
    use std::sync::atomic::Ordering::Relaxed;
    let removed = {
        let mut shaders = SHADERS.lock().unwrap_or_else(|e| e.into_inner());
        let Some(map) = shaders.as_mut() else { return 0 };
        let removed = take_cache_only(map, limit);
        for shader in &removed {
            KEPT[0].fetch_sub(1, Relaxed);
            KEPT[1].fetch_sub(shader.container.len() as u64, Relaxed);
            if let Some(Some(t)) = shader.translated.get() {
                KEPT[2].fetch_sub(1, Relaxed);
                KEPT[3].fetch_sub(t.host.dxil.len() as u64, Relaxed);
            }
        }
        removed
    };
    removed.len()
}

pub(crate) fn trim_inactive_caches(limit: usize, idle: u64) {
    if !make::cache_trim_allowed() {
        return;
    }
    let pipelines = make::trim_inactive(limit, idle);
    let shaders = trim_shaders(limit);
    if pipelines != 0 || shaders != 0 {
        tracing::info!(pipelines, shaders, "memory maintenance: released cache-only pipeline and shader entries");
    }
}

pub(crate) fn cache_counts() -> (u64, u64) {
    make::cache_counts()
}

/// The shared container for `bytes`.
fn shader(stage: &'static str, bytes: &[u8]) -> Arc<Shader> {
    shader_hashed(stage, bytes, blake3::hash(bytes))
}

/// `full` was computed from these bytes, not from a pipeline's short recorded name.
fn shader_hashed(stage: &'static str, bytes: &[u8], full: blake3::Hash) -> Arc<Shader> {
    let mut shaders = SHADERS.lock().unwrap_or_else(|e| e.into_inner());
    shaders
        .get_or_insert_with(HashMap::new)
        .entry(*full.as_bytes())
        .or_insert_with(|| {
            KEPT[0].fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            KEPT[1].fetch_add(bytes.len() as u64, std::sync::atomic::Ordering::Relaxed);
            Arc::new(Shader {
                stage,
                hash: full.to_hex()[..16].to_owned(),
                ambient: (stage == "compute").then(|| crate::ambient::role(bytes)).flatten(),
                container: bytes.to_vec(),
                translated: OnceLock::new(),
                quad: OnceLock::new(),
            })
        })
        .clone()
}

/// A translated shader and the console resources its code reads.
pub(crate) struct Translated {
    pub(crate) host: larp_shader::emit::HostShader,
    pub(crate) used: Vec<larp_shader::UsedResource>,
    /// Whether the shader's code can store to buffer memory ([`stores`]);
    /// true when its code is not known.
    pub(crate) stores: bool,
    /// Whether it can store through raw addresses ([`stores_by_address`]);
    /// true when its code is not known.
    pub(crate) stores_by_address: bool,
    /// Whether it can store to textures through unordered access
    /// ([`stores_images`]); true when its code is not known.
    pub(crate) stores_images: bool,
    /// A compute program's thread-group size on the console (`numthreads`;
    /// a host group runs one console group, whatever its own size).
    pub(crate) threads: Option<[u32; 3]>,
    /// Its code is a replacement's (`crate::shader_replace`), not the translation's.
    pub(crate) replaced: bool,
}

impl Shader {
    /// The translation, made on first use; a shader that does not
    /// translate is logged once.
    pub(crate) fn translated(&self) -> Option<&Translated> {
        timed(
            &self.translated,
            || {
                let zone = larp_tracy::zone!("shader translation", "{} {}", self.stage, self.hash);
                let mut done = translate(&self.container, false);
                drop(zone);
                // A program that does not translate, with a replacement whose interface is made
                // from the console layout (`shader_replace::without_translation`).
                let mut without = false;
                if let Err(e) = &done
                    && let Some(t) = untranslated(&self.container, &self.hash, self.stage)
                {
                    tracing::debug!(
                        stage = self.stage,
                        hash = %self.hash,
                        error = %e,
                        "shader: does not translate, its replacement is used without a translation"
                    );
                    done = Ok(t);
                    without = true;
                }
                // `LARP_SHADER_SAVE=<dir>`: each shader as the title gave it (`.cdxil`) and as
                // translated (`.dxil`), by the hash crash reports name it with
                if let Some(dir) = std::env::var_os("LARP_SHADER_SAVE") {
                    let dir = std::path::PathBuf::from(dir);
                    let _ = std::fs::create_dir_all(&dir);
                    let stem = format!("{}.{}", self.hash, self.stage);
                    let _ = std::fs::write(dir.join(format!("{stem}.cdxil")), &self.container);
                    if let Ok(t) = &done {
                        let _ = std::fs::write(dir.join(format!("{stem}.dxil")), &t.host.dxil);
                    }
                }
                // Our own code for the program in place of the translation's, its bindings the
                // translation's (`shader_replace`); after the save, which keeps the translator's
                // output.
                match &mut done {
                    Ok(t) => {
                        let applied = crate::shader_replace::apply(&self.hash, self.stage, &mut t.host);
                        t.replaced = applied.is_some();
                        if without && applied.is_none() {
                            done = Err("it does not translate, and its replacement was refused".to_owned());
                        }
                    }
                    Err(_) => crate::shader_replace::untranslated(&self.hash, self.stage),
                }
                if let Ok(t) = &done {
                    crate::halves::translated(&self.hash, self.stage, &t.host);
                    #[cfg(feature = "diagnostics")]
                    if let [made, left] = t.host.lds_meetings
                        && made + left > 0
                    {
                        use std::sync::atomic::Ordering::Relaxed;
                        LDS_MEETINGS[0].fetch_add(1, Relaxed);
                        LDS_MEETINGS[1].fetch_add(u64::from(made), Relaxed);
                        LDS_MEETINGS[2].fetch_add(u64::from(left), Relaxed);
                        tracing::debug!(
                            hash = %self.hash,
                            made,
                            left,
                            "console waves in two host waves: LDS meetings made, and left out where no LDS write lies \
                             since they met"
                        );
                    }
                    KEPT[2].fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                    KEPT[3].fetch_add(t.host.dxil.len() as u64, std::sync::atomic::Ordering::Relaxed);
                }
                match &done {
                    Ok(t) => tracing::trace!(
                        stage = self.stage,
                        hash = %self.hash,
                        user_data = t.host.user_data.len(),
                        samplers = t.host.samplers.len(),
                        "shader: translated"
                    ),
                    // One of the title's known ones (#81): counted, and said in one line for all.
                    Err(e) if known::harmless(self.stage, &self.hash, e) => {
                        tracing::debug!(
                            stage = self.stage,
                            hash = %self.hash,
                            error = %e,
                            "shader: does not translate, its pipelines' draws are dropped (known, harmless, see #81)"
                        );
                        known::met();
                    }
                    Err(e) => tracing::warn!(
                        stage = self.stage,
                        hash = %self.hash,
                        error = %e,
                        "shader: does not translate, its pipelines' draws are dropped"
                    ),
                }
                if let Some(e) = larp_shader::emit::live_quads_fell_back() {
                    tracing::debug!(
                        hash = %self.hash,
                        error = %e,
                        "killed lanes: leave at the kill in this program, which does not translate with them going on \
                         with their quad"
                    );
                }
                #[cfg(feature = "diagnostics")]
                if done.is_ok() && self.stage == "pixel" {
                    let kills = larp_shader::emit::live_quad_kills(&self.container);
                    if kills > 0 {
                        use std::sync::atomic::Ordering::Relaxed;
                        LIVE_QUADS[0].fetch_add(1, Relaxed);
                        LIVE_QUADS[1].fetch_add(kills as u64, Relaxed);
                        tracing::trace!(hash = %self.hash, kills, "killed lanes go on with their quad");
                    }
                }
                #[cfg(feature = "diagnostics")]
                if done.is_ok() {
                    use std::sync::atomic::Ordering::Relaxed;
                    for (k, n) in larp_shader::emit::lane_reads(&self.container).into_iter().enumerate() {
                        if n > 0 {
                            LANE_READS[2 * k].fetch_add(1, Relaxed);
                            LANE_READS[2 * k + 1].fetch_add(n as u64, Relaxed);
                        }
                    }
                }
                done.ok()
            },
        )
    }

    /// A pixel program's quad mask variant, made on first use: its translation
    /// that begins by killing the pixels the draw's quad sample mask leaves out
    /// and is depth-tested after it runs
    /// (`larp_shader::emit::translate_quad_masked`). None for other stages, for
    /// a program that does not translate, and for one whose code is a
    /// replacement's (a replacement has no variant): its draws with a quad
    /// sample mask are drawn whole. Each is said once.
    pub(crate) fn quad_translated(&self) -> Option<&Translated> {
        timed(
            &self.quad,
            || {
                if self.stage != "pixel" || self.translated()?.replaced {
                    if self.stage == "pixel" {
                        tracing::warn!(
                            hash = %self.hash,
                            "quad mask variant: none for a replaced pixel program, its draws with a quad sample \
                             mask are drawn whole"
                        );
                    }
                    return None;
                }
                let zone = larp_tracy::zone!("shader translation (quad mask variant)", "{}", self.hash);
                let done = translate(&self.container, true);
                drop(zone);
                match done {
                    Ok(t) => {
                        let first = depth_first(&self.container);
                        let stores = t.stores || t.stores_images;
                        tracing::trace!(
                            hash = %self.hash,
                            depth_tested_first_on_the_console = first,
                            stores,
                            "quad mask variant: translated"
                        );
                        #[cfg(feature = "diagnostics")]
                        crate::draw::quad_variant_translated(first, stores);
                        Some(t)
                    }
                    Err(e) => {
                        tracing::warn!(
                            hash = %self.hash,
                            error = %e,
                            "quad mask variant: does not translate, draws with a quad sample mask are drawn whole"
                        );
                        None
                    }
                }
            },
        )
    }
}

/// The time taken to have a shader's translation (or its quad mask
/// variant's), in ns since the start: by the thread that made it (with the
/// cache's read and the console program's parse; a variant's includes its
/// program's translation where that was made for it), and by threads that
/// waited for another's to be made. Read by the "host pipelines: all made" line.
pub(crate) static TRANSLATION_NS: [std::sync::atomic::AtomicU64; 2] =
    [const { std::sync::atomic::AtomicU64::new(0) }; 2];

/// `cell`'s translation, made by `init` on first use, its time counted in
/// [`TRANSLATION_NS`] unless it was there already.
fn timed(cell: &OnceLock<Option<Translated>>, init: impl FnOnce() -> Option<Translated>) -> Option<&Translated> {
    if let Some(t) = cell.get() {
        return t.as_ref();
    }
    let began = std::time::Instant::now();
    let mut made_here = false;
    let t = cell.get_or_init(|| {
        made_here = true;
        init()
    });
    let ns = u64::try_from(began.elapsed().as_nanos()).unwrap_or(u64::MAX);
    TRANSLATION_NS[usize::from(!made_here)].fetch_add(ns, std::sync::atomic::Ordering::Relaxed);
    t.as_ref()
}

/// Whether the console depth-tests the pixel program of `container` before it
/// runs (its depth control's test-before-the-program bit, 12, with no depth,
/// stencil or coverage export, bits 0 to 2 and 8). For the diagnostics'
/// counts: the translation declares such a program early depth and stencil
/// to the host unless its outputs' kinds forbid it (`larp_shader`
/// `lower::early_depth`), and its quad mask variant does not.
fn depth_first(container: &[u8]) -> bool {
    use larp_shader::{Container, FourCC, HwStage, native::StageIo};
    let Some(programs) = Container::parse(container)
        .ok()
        .and_then(|c| larp_shader::native_programs(c.part(FourCC::DXIL)?.data).ok())
    else {
        return false;
    };
    programs.iter().any(|p| {
        matches!((p.stage, &p.io), (HwStage::Ps, StageIo::Ps { db_shader_control, .. })
            if db_shader_control & 1 << 12 != 0 && db_shader_control & (0b111 | 1 << 8) == 0)
    })
}

/// The pixel stage of the quad mask variant of a pipeline that has none, for
/// its first stage `first` (`larp_shader::emit::quad_mask_ps`): it reads
/// nothing of the title's and stores nothing.
pub(crate) fn quad_mask_stage(first: &Shader) -> Option<Arc<Shader>> {
    let host = match larp_shader::emit::quad_mask_ps(&first.translated()?.host.dxil) {
        Ok(host) => host,
        Err(e) => {
            tracing::warn!(first = %first.hash, error = %e, "quad mask variant: no pixel stage made");
            return None;
        }
    };
    let translated = OnceLock::new();
    let _ = translated.set(Some(Translated {
        host,
        used: Vec::new(),
        stores: false,
        stores_by_address: false,
        stores_images: false,
        threads: None,
        replaced: false,
    }));
    Some(Arc::new(Shader {
        stage: "pixel",
        // (not a program's hash: nothing is found by it)
        hash: format!("{}-quad-mask", first.hash),
        ambient: None,
        container: Vec::new(),
        translated,
        quad: OnceLock::new(),
    }))
}

/// For a program that does not translate, what its replacement binds when
/// the folder has one with an interface (`shader_replace::without_translation`),
/// and the console resources its code reads, as [`translate`] gives them.
fn untranslated(container: &[u8], hash: &str, stage: &str) -> Option<Translated> {
    use larp_shader::{Container, FourCC};
    let c = Container::parse(container).ok()?;
    let programs = larp_shader::native_programs(c.part(FourCC::DXIL)?.data).ok()?;
    use larp_shader::HwStage;
    let native = programs.iter().find(|p| matches!(p.stage, HwStage::Vs | HwStage::Ps | HwStage::Ms | HwStage::Cs))?;
    let host = crate::shader_replace::without_translation(hash, stage, native)?;
    Some(native_half(host, programs))
}

/// The translation of `container`, or with `quad_masked` its quad mask variant
/// (`larp_shader::emit::translate_quad_masked`).
fn translate(container: &[u8], quad_masked: bool) -> Result<Translated, String> {
    use larp_shader::{Container, FourCC};
    // The translation depends on it (a view index past a capped heap).
    crate::descriptor::host::probe_view_limit();
    let c = Container::parse(container).map_err(|e| e.to_string())?;
    let programs = match c.part(FourCC::DXIL) {
        Some(part) => larp_shader::native_programs(part.data).map_err(|e| e.to_string())?,
        None => Vec::new(),
    };
    let host = if quad_masked {
        crate::shader_cache::host_shader_quad_masked(container)?
    } else {
        crate::shader_cache::host_shader(container)?
    };
    Ok(native_half(host, programs))
}

/// [`Translated`] of `host` and the console programs of its container.
fn native_half(host: larp_shader::emit::HostShader, programs: Vec<larp_shader::NativeProgram>) -> Translated {
    use larp_shader::HwStage;
    let stores = programs.is_empty() || programs.iter().any(stores);
    let stores_by_address = programs.is_empty() || programs.iter().any(stores_by_address);
    let stores_images = programs.is_empty() || programs.iter().any(stores_images);
    let threads = programs.iter().find_map(|p| match p.io {
        larp_shader::native::StageIo::Cs(cs) => Some(cs.threads),
        _ => None,
    });
    let used = programs
        .into_iter()
        .find(|p| {
            matches!(
                p.stage,
                HwStage::Vs | HwStage::Ps | HwStage::Ms | HwStage::Cs
            )
        })
        .map(|p| p.used)
        .unwrap_or_default();
    Translated { host, used, stores, stores_by_address, stores_images, threads, replaced: false }
}

/// The console's ray-tracing structure builder (`XboxBvhBuilder.dll`; its programs are the
/// ones with a spilled user-data table) never runs: its calls are answered by host structures
/// (`crate::bvh`), so its stages are dispatched only when those calls are not hooked. Its
/// pipelines are created by the DLL as any other; none gets a host pipeline, and a dispatch of
/// one is dropped (`draw.rs`).
/// Whether `shaders` are a pipeline of the structure builder.
fn of_builder(shaders: &[Arc<Shader>]) -> bool {
    use larp_shader::{Container, FourCC};
    let [shader] = shaders else { return false };
    if shader.stage != "compute" {
        return false;
    }
    let Ok(c) = Container::parse(&shader.container) else {
        return false;
    };
    c.part(FourCC::DXIL)
        .and_then(|part| larp_shader::native_programs(part.data).ok())
        .is_some_and(|programs| programs.iter().any(larp_shader::spill::is_spilled))
}

/// Whether the title's pipeline `this` is one of the structure builder's.
pub(crate) fn is_builder(this: This) -> bool {
    !this.is_null() && pipeline(this).builder
}

/// Whether a console program can store to buffer memory: it has a buffer,
/// typed-buffer, scalar-memory, flat or global store or atomic, or code
/// that is not all known (an instruction of those kinds outside our table,
/// an indirect jump, code that does not decode). Stores to textures
/// (image instructions) and to the program's own scratch memory do not
/// count: neither reaches a buffer's host copy. After upstream #413,
/// which leaves scalar-memory stores out and counts image stores.
fn stores(program: &larp_shader::NativeProgram) -> bool {
    use larp_shader::gfx10::{Encoding, decode};
    let Ok(code) = decode(&program.code) else {
        return true;
    };
    code.iter().any(|i| {
        let name = i.name();
        match i.encoding {
            Encoding::Mubuf
            | Encoding::Mtbuf
            | Encoding::Smem
            | Encoding::Flat
            | Encoding::Global => name.is_none_or(|n| {
                (n.contains("store") || n.contains("atomic")) && !n.contains("scratch")
            }),
            Encoding::Sop1 => name.is_none_or(|n| matches!(n, "s_setpc_b64" | "s_swappc_b64")),
            _ => false,
        }
    })
}

/// Whether a console program can store to a texture through unordered
/// access: an image store or atomic, or code that does not decode. With
/// [`stores`] these are all of a program's unordered-access writes.
fn stores_images(program: &larp_shader::NativeProgram) -> bool {
    use larp_shader::gfx10::{Encoding, decode};
    let Ok(code) = decode(&program.code) else {
        return true;
    };
    code.iter().any(|i| {
        matches!(i.encoding, Encoding::Mimg) && i.name().is_none_or(|n| n.contains("store") || n.contains("atomic"))
    })
}

/// Whether a console program can store through a raw address (title
/// memory by address, `memory.rs`): a flat, global or scalar-memory store
/// or atomic, or code that is not all known. A program that reads by
/// address and stores only through its views writes no copy of title
/// memory by address.
fn stores_by_address(program: &larp_shader::NativeProgram) -> bool {
    use larp_shader::gfx10::{Encoding, decode};
    let Ok(code) = decode(&program.code) else {
        return true;
    };
    code.iter().any(|i| {
        let name = i.name();
        match i.encoding {
            Encoding::Smem | Encoding::Flat | Encoding::Global => {
                name.is_none_or(|n| (n.contains("store") || n.contains("atomic")) && !n.contains("scratch"))
            }
            Encoding::Sop1 => name.is_none_or(|n| matches!(n, "s_setpc_b64" | "s_swappc_b64")),
            _ => false,
        }
    })
}

#[repr(C)]
struct Pipeline {
    object: Object,
    packet: [u32; 8],
    /// Each used stage's container.
    shaders: Vec<Arc<Shader>>,
    /// Whether a list has bound it yet (its shaders are logged then).
    bound: std::sync::atomic::AtomicBool,
    /// What its host pipeline is made from, and the host pipeline once made
    /// (by a worker: the title may release the pipeline meanwhile).
    host: Arc<make::Pending>,
    /// Its quad mask variant's ([`quad_pipeline`]): the one queued at the
    /// start if the list had it (`make::listed`), else queued when a draw
    /// first asks for it.
    quad: OnceLock<Arc<make::Pending>>,
    /// One of the ray-tracing structure builder's ([`of_builder`]): never made nor run.
    builder: bool,
    /// Cached skip verdict ([`is_skipped`]): 0 not asked yet, 1 runs always,
    /// 2 never runs, else runs one frame in that many. The skip set is read
    /// once per process, so the verdict never goes stale.
    skip: std::sync::atomic::AtomicU32,
}
const _: () = assert!(offset_of!(Pipeline, packet) == 0x10);

/// Stage names, in description order.
const GRAPHICS_STAGES: [&str; 5] = ["vertex", "pixel", "domain", "hull", "geometry"];

fn pipeline<'a>(this: This) -> &'a Pipeline {
    // SAFETY: the title passes one of our pipelines.
    unsafe { &*this.cast::<Pipeline>() }
}

/// List method: logs each pipeline's shaders the first time a list binds
/// it, so a run lists the shaders its frames need first.
pub(crate) fn bound(this: This) {
    if this.is_null() {
        return;
    }
    let p = pipeline(this);
    if p.bound.load(std::sync::atomic::Ordering::Relaxed) || p.bound.swap(true, std::sync::atomic::Ordering::Relaxed) {
        return;
    }
    let frame = crate::frame::current();
    for shader in &p.shaders {
        tracing::trace!(pipeline = ?this, frame, stage = shader.stage, size = shader.container.len(), hash = %shader.hash, "pipeline: first bind");
    }
}

/// The host pipeline of a title pipeline; `None` if one of its shaders does
/// not translate, the host refuses it, or it is still being made (its first
/// use starts that, see [`make`]).
pub(crate) fn host_pipeline<'a>(this: This) -> Option<&'a host::HostPipeline> {
    if this.is_null() {
        return None;
    }
    make::ready(&pipeline(this).host)
}

/// The quad mask variant of a title pipeline's host pipeline: its pixel
/// program's variant in place of the program (`Shader::quad_translated`), or a
/// pixel stage that kills by the mask where it has none, and the sample mask
/// all enabled (the quad mask takes the pipeline's place). Queued on first use;
/// `None` while it is being made, or if it cannot be made.
pub(crate) fn quad_pipeline<'a>(this: This) -> Option<&'a host::HostPipeline> {
    if this.is_null() {
        return None;
    }
    let p = pipeline(this);
    make::ready(p.quad.get_or_init(|| make::shared(make::Pending::quad_of(&p.host))))
}

/// Host pipelines queued and not made yet.
pub(crate) fn making() -> u64 {
    make::waiting()
}

/// Host pipelines, for the performance panel: made (compiled by the
/// driver) and loaded from the library since the start; being made now (our
/// translation and the driver's compile), and queued and not made yet.
pub(crate) fn host_counts() -> [u64; 4] {
    use std::sync::atomic::Ordering::Relaxed;
    [blobs::MADE.load(Relaxed), blobs::LOADED.load(Relaxed), make::making_now(), make::waiting()]
}

/// Draws and dispatches dropped since the last [`take_drops`], by reason
/// (diagnostics).
#[cfg(feature = "diagnostics")]
static DROPS: Mutex<Option<HashMap<String, u64>>> = Mutex::new(None);

/// Skip groups transplanted from Victory / Old Wolf
/// (`bymsec/victory-rx580`, the RX 580 fork of Simo's fork of Marvisak's
/// VIctory; GPL-3.0, same license as this tree): the shader-hash lists of
/// its `rx580/skip/skip_<group>.txt`, verbatim. The hashes are the same
/// 16 hex digits of BLAKE3 this layer logs, so the lists carry over 1:1.
///
/// Only the groups the Victory notes treat as cosmetic are embedded.
/// Deliberately NOT embedded: `water` (broke a mission there), `shadow`,
/// `bvhskin`, `probes`, `spfilter` and `spinject` (they feed lighting or
/// game logic, not just looks). Cutting a pass is a gameplay change, not
/// only a visual one: test one group at a time on hardware.
///
/// `LARP_SKIP_GROUPS` (default off in code; the RX 580 profile turns it
/// on): `safe` for every group below, or a comma list of group names,
/// each optionally rate-limited as `name%2` / `name%4` (runs one frame
/// in 2 / 4, the Victory `%<n>` convention; no suffix runs never).
/// `off` (or unset) disables the groups entirely.
const SKIP_GROUPS: &[(&str, &str)] = &[
    ("ao", "070a5e1b3f1bd670 07860276c957054a 117143a278e9a631 13dd5be96e016b65 3811b0734e389cd6 407d9e8a4dae72e5 504f6fdf91660520 6b48bef1005f4f2f 6edbbef18c70bf09 78c04f8d197a2904 81e79f687ae84943 98888f39b68dbfde 9b0e0aa220136c9b a9e59694d0fced97 d2acc0bad48916d2 dd4e462e22e17379 e24dff38794241ab e328f21c870d6a84 ee06113096e622fc fd6bee808eca9976 fe03b25eb33f3ad2"),
    ("fogvol", "04be1ad677ff1627 08055d95e9ee79c0 1a90e86251be0059 2c2075d881142585 34d88edf583f3778 4edee813f2d43b22 68029c67dca01425 731a39171b568298 738d38d6515d3176 7ddd1b511732d145 80bdad8d1c7d2579 914e86141fa3b37f 9381f54ec01b7adb a3d1a26ad0c8c2cd b7de1a805fbbac3c ce2378e5e8711aad e10bafd88a7467ad eac3d51050d9cc0c f1bebc473f4923fc"),
    ("cloudbake", "0908c3a85098c08c 136986812880cead 1f69e52b2cb228b9 34d88edf583f3778 3ba43788837929e2 4ceef06fab7b49dc 5aaa5696da08522b 5b2ce592c3a5dd09 6336cb3769fc53d7 73f5ecacf7b91cad 7ec32976ba4a1227 89106710b9d623ca 8b9483919d8d5e99 9938c251a313fe28 a3d1a26ad0c8c2cd a64f464c720ebaed bf59ac28a62312e6 c646797e77de849a cf7a9d328289d2a8 ef05293f6107fc99 f42a5dca3107b08e fd3c748e840337a9"),
    ("farshadow", "0275bde6a28e48ad 08ef61b38bdc988b 1250dc0656b3c091 17829ac71aab4e8d 221925bf9ed4e06e 22f3f0f74693bff9 3e55d5ea47dbcfb1 43ce3255529b200a 534b3645dd344ab2 58eaf4a171102e0a 693d1d787d4a22eb 7ec122fc9eedf367 7f2808ba4a8ce8ad 813783478ebb80e6 881646f629ed5b13 9701445db7a7e2f9 9ad3577822ed8af2 a0544eac81df1fc8 a1b20bc47e3c9597 a1e563ed5a217ebb a41f0b553a07e79d a96bb7e19625fc8d afeea48bbb9913ad b0f711280e298008 b1e1f8b58b12a8bb b261b29557774953 ba263b6ab4b6d619 c256ba4a5ae07ebe c2d3fdeffa839418 d2f4f8e0e2610d8c d4c32d1ea3b676be d50c03da6d935d87 e3060eb595e4972e e8c962358d862e3f e9c39e7efe3c508d f656e96a62bb116b f802d53d26885280 fb515ca95d694c18 ff6a098566877642 ffd9788ba9fec033"),
    ("cableshadow", "7eefb872d56bb1d8 32c5e0e62380b489 eab4a88c7de802ef 8c5512c9589ff899 4c7bfa5c7bc65187 fc5d110dd4d27520"),
    ("killfx", "2aa06cafcc9be3ea e85aaf54ee791f05 618a9eb51df0501d c3878e7eee5ae6e5"),
    ("sptrace", "f22a76fcb967ee59"),
    ("sprays", "39f0e9aeb156a61c cb6adcc6da2613ff 66d8f8f6a74feddb 2809db6c31de483d df93b9fe80e2b9c2 76fdb58dbf701cbe ffdb43445541c981"),
    ("probegather", "09b5889f51b2bf19 0b922bb75dab88ed 14264103296aa43a 1a1c5c02e73751b6 24da8a76ee9d2bda 27eda70a9b51b1b7 29dc558346584906 2fe078146e7045ff 3592426e3e9142d8 36f04a4ed0ad1d9b 3d121c93c7f9a057 4a1a6cda9de2974b 5964b734c70b91eb 5f13c9550dc4ab39 64673ea7805c27be 655606bde02cfb00 81560230fcde2b0a a119712dc08b0171 a53a7977fe762268 a74a0746279f960d aeb93e0888250bd3 b2efa9e53e9aa087 b58eb3ca6ee46427 b80cd30e37e3fa05 be14e72d86362031 c519f7a7946e3702 ce33eeaaf36bce05 cfd83392ec9ae408 d7752c9f275803d8 f607780aa8e502d0"),
];

/// Records `hash` running one frame in `every` (0: never), keeping the
/// entry that runs least when a hash is named twice.
fn merge_skip(all: &mut HashMap<String, u32>, hash: String, every: u32) {
    let kept = all.entry(hash).or_insert(every);
    *kept = if *kept == 0 || every == 0 { 0 } else { every.max(*kept) };
}

/// The 16-digit shader hashes in `value` and one frame in how many each
/// runs in (0: never): comma/space separated hashes, a `%<2..15>` line
/// rate-limiting the hashes after it (`%0`: never again, the Victory
/// skip-file convention), or a `hash%<n>` suffix on one hash. An optional
/// `0x` prefix is accepted (`LARP_LEAVE_OUT`'s spelling).
fn parse_skip_hashes(value: &str, warn: bool) -> HashMap<String, u32> {
    let mut all = HashMap::new();
    let mut every = 0;
    for line in value.lines().map(str::trim) {
        if line.starts_with('#') {
            continue;
        }
        if let Some(rate) = line.strip_prefix('%') {
            every = rate
                .trim()
                .parse()
                .ok()
                .filter(|n| (2..=15).contains(n))
                .unwrap_or(0);
            continue;
        }
        for token in line.split(|c: char| c == ',' || c == ';' || c.is_whitespace()) {
            let token = token.trim();
            if token.is_empty() {
                continue;
            }
            let (hash, rate) = match token.split_once('%') {
                Some((hash, rate)) => (
                    hash,
                    rate.parse().ok().filter(|n| *n == 0 || (2..=15).contains(n)),
                ),
                None => (token, Some(every)),
            };
            let hash = hash
                .strip_prefix("0x")
                .or_else(|| hash.strip_prefix("0X"))
                .unwrap_or(hash)
                .to_ascii_lowercase();
            if hash.len() == 16 && hash.bytes().all(|byte| byte.is_ascii_hexdigit()) {
                merge_skip(&mut all, hash, rate.unwrap_or(0));
            } else if warn {
                tracing::warn!(
                    token,
                    "LARP_SKIP_PIPELINES: expects 16-digit shader hashes, this one is ignored"
                );
            }
        }
    }
    all
}

/// The hashes `LARP_SKIP_GROUPS` names (see [`SKIP_GROUPS`]).
fn parse_skip_groups(value: Option<&str>) -> HashMap<String, u32> {
    let mut all = HashMap::new();
    let Some(value) = value else {
        return all;
    };
    for raw in value.split(',') {
        let token = raw.trim().to_ascii_lowercase();
        if token.is_empty() {
            continue;
        }
        if matches!(token.as_str(), "off" | "0" | "none" | "false" | "no") {
            // `off` anywhere wins: `LARP_SKIP_GROUPS=off` is the way back
            // to no groups, whatever else the profile left in the value.
            return HashMap::new();
        }
        let (name, every) = match token.split_once('%') {
            Some((name, rate)) => (
                name,
                rate.parse()
                    .ok()
                    .filter(|n| *n == 0 || (2..=15).contains(n))
                    .unwrap_or(0),
            ),
            None => (token.as_str(), 0),
        };
        if matches!(name, "safe" | "all-safe" | "1" | "on" | "true" | "yes") {
            for (_, hashes) in SKIP_GROUPS {
                for hash in hashes.split_whitespace() {
                    merge_skip(&mut all, hash.to_owned(), every);
                }
            }
            continue;
        }
        match SKIP_GROUPS.iter().find(|(group, _)| *group == name) {
            Some((_, hashes)) => {
                for hash in hashes.split_whitespace() {
                    merge_skip(&mut all, hash.to_owned(), every);
                }
            }
            None => {
                let known: Vec<&str> = SKIP_GROUPS.iter().map(|(group, _)| *group).collect();
                tracing::warn!(
                    group = name,
                    known = ?known,
                    "LARP_SKIP_GROUPS: unknown group, ignored (water/shadow/bvhskin/probes/spfilter/spinject are deliberately not embedded)"
                );
            }
        }
    }
    all
}

/// Every skipped shader hash and one frame in how many it runs in
/// (0: never), read once per process: `LARP_SKIP_GROUPS` (the Victory
/// groups), `LARP_SKIP_PIPELINES` (hashes) and `LARP_LEAVE_OUT` (the
/// older compile-only spelling, now the same permanent skip: left out
/// of the compile queue and of the frame alike).
fn skips() -> &'static HashMap<String, u32> {
    static SKIPS: OnceLock<HashMap<String, u32>> = OnceLock::new();
    SKIPS.get_or_init(|| {
        let mut all = parse_skip_groups(std::env::var("LARP_SKIP_GROUPS").ok().as_deref());
        let named = std::env::var("LARP_SKIP_PIPELINES").unwrap_or_default();
        for (hash, every) in parse_skip_hashes(&named, true) {
            merge_skip(&mut all, hash, every);
        }
        // `make::leave_out` reports invalid entries itself; parse quietly.
        let left_out = std::env::var("LARP_LEAVE_OUT").unwrap_or_default();
        for (hash, every) in parse_skip_hashes(&left_out, false) {
            merge_skip(&mut all, hash, every);
        }
        if !all.is_empty() {
            let permanent = all.values().filter(|every| **every == 0).count();
            tracing::info!(
                shaders = all.len(),
                permanent,
                "draws and dispatches left out (LARP_SKIP_GROUPS, LARP_SKIP_PIPELINES, LARP_LEAVE_OUT); permanent ones are not compiled"
            );
        }
        all
    })
}

/// The shader of `shaders` that is left out, and one frame in how many
/// it runs in (0: never).
fn skipped_shader(shaders: &[Arc<Shader>]) -> Option<(&str, u32)> {
    let all = skips();
    if all.is_empty() {
        return None;
    }
    shaders
        .iter()
        .find_map(|shader| Some((shader.hash.as_str(), *all.get(&shader.hash)?)))
}

/// Whether a pipeline of `shaders` never runs, so it is never compiled
/// either (a rate-limited skip still runs some frames and is made).
pub(crate) fn skipped_always(shaders: &[Arc<Shader>]) -> bool {
    matches!(skipped_shader(shaders), Some((_, 0)))
}

/// Whether what `this` draws or dispatches is left out this frame. The
/// verdict is cached on the pipeline (the skip set is fixed for the
/// process), so the per-command cost is one atomic load, not a hash
/// lookup per shader.
pub(crate) fn is_skipped(this: This) -> bool {
    use std::sync::atomic::Ordering::Relaxed;
    if this.is_null() {
        return false;
    }
    let p = pipeline(this);
    let kept = p.skip.load(Relaxed);
    let verdict = if kept != 0 {
        kept
    } else {
        let verdict = match skipped_shader(&p.shaders) {
            None => 1,
            Some((_, 0)) => 2,
            Some((_, every)) => every,
        };
        p.skip.store(verdict, Relaxed);
        verdict
    };
    match verdict {
        1 => false,
        2 => true,
        every => crate::frame::current() % u64::from(every) != 0,
    }
}

/// Counts a draw or dispatch of `this` intentionally skipped or dropped
/// for want of a host pipeline (diagnostics).
#[cfg(feature = "diagnostics")]
pub(crate) fn note_drop(this: This) {
    let why = if this.is_null() {
        Some("no pipeline set".to_owned())
    } else {
        let p = pipeline(this);
        skipped_shader(&p.shaders)
            .map(|(hash, _)| format!("skipped shader {hash}"))
            .or_else(|| {
                let why = make::missing(&p.host);
                if why.as_deref() == Some("being made") {
                    make::note_dropped(&p.host);
                }
                why
            })
    };
    if let Some(why) = why {
        note_why_of(this, why);
    }
}

/// Counts a draw or dispatch dropped for `why` (diagnostics).
#[cfg(feature = "diagnostics")]
pub(crate) fn note_why(why: String) {
    note_why_of(std::ptr::null_mut(), why);
}

/// [`note_why`] for a draw or dispatch of `this`: its listing line names
/// the pipeline's programs (and whether they are the structure builder's).
#[cfg(feature = "diagnostics")]
pub(crate) fn note_why_of(this: This, why: String) {
    crate::capture::op(0, || {
        let mut line = format!("DROPPED {why}");
        if !this.is_null() {
            let p = pipeline(this);
            for shader in &p.shaders {
                line.push_str(" | ");
                line.push_str(&shader.hash);
                if p.builder {
                    line.push_str(" (the structure builder's)");
                }
            }
        }
        line
    });
    let mut drops = DROPS.lock().unwrap_or_else(|e| e.into_inner());
    *drops.get_or_insert_with(HashMap::new).entry(why).or_default() += 1;
}

/// The drops counted since the last call, most first (diagnostics).
#[cfg(feature = "diagnostics")]
pub(crate) fn take_drops() -> Vec<(String, u64)> {
    let drops = DROPS.lock().unwrap_or_else(|e| e.into_inner()).take();
    let mut drops: Vec<(String, u64)> = drops.into_iter().flatten().collect();
    // Frame reports only show the first 40 reasons. Keep ties ordered so
    // a HashMap iteration order change cannot change which reasons appear.
    drops.sort_unstable_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    drops
}

/// The stage's container, if it has one.
fn copy(stage: &'static str, code: &Bytecode) -> Option<Arc<Shader>> {
    if code.code.is_null() || code.size == 0 {
        return None;
    }
    // SAFETY: the title passes `size` bytes of shader code.
    Some(shader(stage, unsafe {
        std::slice::from_raw_parts(code.code, code.size)
    }))
}

fn hand_out(
    shaders: Vec<Arc<Shader>>,
    graphics: Option<Arc<host::GraphicsState>>,
    mut record: created::Record,
    iid: *const Iid,
    out: *mut This,
) -> HRESULT {
    tracing::trace!(?shaders, "pipeline: created");
    let host = make::Pending::new(shaders.clone(), graphics);
    let builder = of_builder(&shaders);
    // The structure builder's are never made, and neither is a permanently
    // skipped pipeline (`LARP_SKIP_GROUPS` / `LARP_SKIP_PIPELINES` /
    // `LARP_LEAVE_OUT`): it is not queued for the workers and not listed
    // for the next start, so a skip group also cuts the compile queue.
    // A rate-limited skip (`%2`/`%4`) still runs some frames, so it is
    // made as usual. Every other pipeline is queued now.
    let host = if builder || shaders.is_empty() || skipped_always(&shaders) {
        Arc::new(host)
    } else {
        for s in &shaders {
            record.shader(s);
        }
        created::note(host.key(), &record, &shaders);
        make::created(host)
    };
    let quad = OnceLock::new();
    let pipeline = Box::new(Pipeline {
        object: Object::new(&FUNCTIONS),
        packet: [0; 8],
        host,
        quad,
        builder,
        shaders,
        bound: std::sync::atomic::AtomicBool::new(false),
        skip: std::sync::atomic::AtomicU32::new(0),
    });
    object::hand_out(PIPELINE, pipeline, iid, &PIPELINE_IIDS, out)
}

/// Device method.
pub(crate) extern "system" fn create_graphics(
    _: This,
    desc: *const GraphicsHead,
    iid: *const Iid,
    out: *mut This,
) -> HRESULT {
    // SAFETY: the title passes a description (null is tolerated).
    let Some(desc) = (unsafe { desc.as_ref() }) else {
        return E_INVALIDARG;
    };
    let stages = GRAPHICS_STAGES.iter().zip(&desc.stages);
    let shaders = stages.filter_map(|(s, c)| copy(s, c)).collect();
    hand_out(shaders, None, created::Record::new(false), iid, out)
}

/// Device method.
pub(crate) extern "system" fn create_compute(
    _: This,
    desc: *const ComputeHead,
    iid: *const Iid,
    out: *mut This,
) -> HRESULT {
    // SAFETY: the title passes a description (null is tolerated).
    let Some(desc) = (unsafe { desc.as_ref() }) else {
        return E_INVALIDARG;
    };
    hand_out(
        copy("compute", &desc.stage).into_iter().collect(),
        None,
        created::Record::new(false),
        iid,
        out,
    )
}

/// Device method 0x1f0: the plain compute description plus console
/// extensions `(desc, extension count, extensions, iid, out)`.
/// shortcut: the extensions (console shader settings) are ignored, as is
/// the rest of the description.
pub(crate) extern "system" fn create_compute_x(
    this: This,
    desc: *const ComputeHead,
    _extensions: u32,
    _extended: *const u8,
    iid: *const Iid,
    out: *mut This,
) -> HRESULT {
    create_compute(this, desc, iid, out)
}

/// A pipeline described as a stream: its size and the subobjects, each a
/// type then its data, padded to 8 bytes before the next subobject.
#[repr(C)]
pub(crate) struct StreamDesc {
    size: usize,
    stream: *const u8,
}

/// A subobject type's size (type included), and the stage it is if it is a
/// shader. The console numbers amplification and mesh shaders 23 and 24
/// (PC: 24 and 25); its own types from 25 on are not sized yet.
fn subobject(kind: u32) -> Option<(usize, Option<&'static str>)> {
    let stage = |name| Some((24, Some(name)));
    match kind {
        1 => stage("vertex"),
        2 => stage("pixel"),
        3 => stage("domain"),
        4 => stage("hull"),
        5 => stage("geometry"),
        6 => stage("compute"),
        23 => stage("amplification"),
        24 => stage("mesh"),
        0 => Some((16, None)),
        12 | 19 => Some((24, None)),
        7 | 15 => Some((40, None)),
        8 => Some((336, None)),
        10 => Some((48, None)),
        11 => Some((56, None)),
        17 => Some((16, None)),
        21 => Some((64, None)),
        22 => Some((32, None)),
        9 | 13 | 14 | 16 | 18 | 20 => Some((8, None)),
        _ => None,
    }
}

/// Bytes of a subobject the reader uses, excluding its trailing alignment.
/// Blend and sample-description subobjects are padded to 8 bytes for the next
/// subobject, but the final subobject need not include that padding.
fn subobject_data_size(kind: u32, padded_size: usize) -> usize {
    let data_size = match kind {
        8 => std::mem::size_of::<windows::Win32::Graphics::Direct3D12::D3D12_BLEND_DESC>(),
        17 => std::mem::size_of::<windows::Win32::Graphics::Dxgi::Common::DXGI_SAMPLE_DESC>(),
        _ => return padded_size,
    };
    4 + data_size
}

/// The exclusive end of a subobject. A missing alignment tail is allowed
/// only when the subobject's data ends exactly at the end of the stream.
fn subobject_end(at: usize, padded_size: usize, data_size: usize, total: usize) -> Option<usize> {
    let data_end = at.checked_add(data_size)?;
    let padded_end = at.checked_add(padded_size)?;
    if padded_end <= total {
        Some(padded_end)
    } else {
        (data_end == total).then_some(data_end)
    }
}
/// Device method: a pipeline from a stream; the shaders are kept, and the
/// graphics state for the host pipeline.
pub(crate) extern "system" fn create_stream(
    _: This,
    desc: *const StreamDesc,
    iid: *const Iid,
    out: *mut This,
) -> HRESULT {
    // SAFETY: the title passes a description (null is tolerated).
    let Some(desc) = (unsafe { desc.as_ref() }) else {
        return E_INVALIDARG;
    };
    if desc.stream.is_null() {
        return E_INVALIDARG;
    }
    let mut shaders = Vec::new();
    let mut graphics = host::GraphicsState::default();
    let mut record = created::Record::new(true);
    let mut at = 0;
    while desc
        .size
        .checked_sub(at)
        .is_some_and(|remaining| remaining >= 8)
    {
        // SAFETY: inside the stream the title passes.
        let kind = unsafe { desc.stream.add(at).cast::<u32>().read_unaligned() };
        let Some((size, stage)) = subobject(kind) else {
            tracing::warn!(
                kind,
                at,
                "pipeline subobject: of unknown size, the rest of the description is ignored"
            );
            break;
        };
        let data_size = subobject_data_size(kind, size);
        let Some(end) = subobject_end(at, size, data_size, desc.size) else {
            tracing::warn!(
                kind,
                at,
                size,
                data_size,
                total = desc.size,
                "pipeline subobject: truncated, the description is rejected"
            );
            return E_INVALIDARG;
        };
        if let Some(stage) = stage {
            // SAFETY: a shader subobject has its bytecode at +8.
            let code = unsafe { &*desc.stream.add(at + 8).cast::<Bytecode>() };
            shaders.extend(copy(stage, code));
        }
        // SAFETY: the subobject's data bytes, `data_size`, were checked above.
        unsafe {
            if graphics.read(kind, desc.stream.add(at)) {
                record.subobject(kind, desc.stream.add(at), data_size);
            }
        }
        at = end;
    }
    hand_out(shaders, Some(Arc::new(graphics)), record, iid, out)
}

extern "system" fn query(this: This, iid: *const Iid, out: *mut This) -> HRESULT {
    let found = object::is(iid, &PIPELINE_IIDS).then_some(this);
    object::answer(PIPELINE, iid, found, out)
}
extern "system" fn release(this: This) -> u32 {
    object::release_boxed::<Pipeline>(this)
}

/// IUnknown 3, object 4, device child 1, pipeline 3.
static FUNCTIONS: Table<24> = {
    let mut f = object::d3d12_object(object::missing_table::<PIPELINE, 24>());
    f[0] = query as *const ();
    f[2] = release as *const ();
    f[7] = object::parent_device as *const (); // 0x38
    Table(f)
};

mod blobs;
pub(crate) use blobs::{WindowsIdentity, set_windows_identity};
mod created;
pub(crate) mod host;
mod known;
mod make;
mod manifest;
pub(crate) mod samplers;

/// Has the blobs' writer append to the lists of the title's creations
/// (`blobs::save_soon`); called by the host's sweep.
pub(crate) fn save_lists_soon() {
    blobs::save_soon();
}

/// The pipelines' part of the report when the host device is removed
/// (`blobs::removal_note`).
pub(crate) fn removal_note() -> String {
    blobs::removal_note()
}

/// `dump` prints every thread's stack (`larp_loader::dump_stacks`); the
/// stall observer calls it once a run, at its second report of a stall
/// (`crate::stall`).
pub fn stacks_at_stall(dump: fn()) {
    crate::stall::stacks_with(dump);
}

pub use make::configure_graphics_pipeline_residency;

/// Keeps compiled host pipelines, and the list of the pipelines the title
/// creates, in `dir` (a folder of the cache) across runs.
pub fn use_pipeline_cache(dir: std::path::PathBuf) {
    blobs::use_pipeline_cache(dir);
}

/// The title's watchdog heartbeat is at `at` (`larp_loader::watchdog_heartbeat`):
/// while the title's threads wait for pipelines it is fed ([`make`]).
pub fn feed_watchdog_at(at: usize) {
    make::feed_watchdog_at(at);
}

/// Whether the title is kept at its menu while its pipelines are made
/// (`make::holding_input`).
pub fn holding_input() -> bool {
    make::holding_input()
}

/// Holds the calling title thread until every queued pipeline is made
/// (`make::wait_until_all_made`).
pub fn wait_until_all_made() {
    make::wait_until_all_made();
}

/// The detour that calls [`wait_until_all_made`] is placed
/// (`make::render_phases_hooked`).
pub fn render_phases_hooked() {
    make::render_phases_hooked();
}

/// Before the host device is made (`blobs::prepare_host`).
pub(crate) fn prepare_host() {
    blobs::prepare_host();
}

/// At the end of a run: the pipelines' blobs still queued are written
/// (`blobs::end`), and the title's creations the lists on disk lack
/// (`created::save`).
pub fn save_pipeline_cache() {
    blobs::end();
    blobs::save_created();
}

/// The diagnostics report's line of the pipeline blobs (`blobs::report`).
#[cfg(feature = "diagnostics")]
pub(crate) fn blobs_report() {
    blobs::report();
}

/// Pixel programs translated (or taken from the cache) whose killed lanes go on with their
/// quad, and their kills (`larp_shader::emit::live_quad_kills`).
#[cfg(feature = "diagnostics")]
static LIVE_QUADS: [std::sync::atomic::AtomicU64; 2] = [const { std::sync::atomic::AtomicU64::new(0) }; 2];

/// Compute programs translated (or taken from the cache), not replaced, whose console waves run
/// as two host waves that meet around their LDS accesses, with their meetings made and left out
/// (`larp_shader::emit::HostShader::lds_meetings`).
#[cfg(feature = "diagnostics")]
static LDS_MEETINGS: [std::sync::atomic::AtomicU64; 3] = [const { std::sync::atomic::AtomicU64::new(0) }; 3];

/// The diagnostics report's line of [`LDS_MEETINGS`].
#[cfg(feature = "diagnostics")]
pub(crate) fn lds_meetings_report() {
    use std::sync::atomic::Ordering::Relaxed;
    tracing::debug!(
        "compute programs whose console waves are two host waves meeting around their LDS accesses: {} \
         translated since the start, {} meetings made in them and {} left out where no LDS write lies since \
         they met (each named in a line \"console waves in two host waves\")",
        LDS_MEETINGS[0].load(Relaxed),
        LDS_MEETINGS[1].load(Relaxed),
        LDS_MEETINGS[2].load(Relaxed)
    );
}

/// Programs translated (or taken from the cache) that read other lanes as the console's lanes, and
/// those instructions, by kind (`larp_shader::emit::lane_reads`): pixel reads within a quad,
/// compute samples with implicit derivatives, `ds_bpermute_b32` in a compute wave of 64.
#[cfg(feature = "diagnostics")]
static LANE_READS: [std::sync::atomic::AtomicU64; 6] = [const { std::sync::atomic::AtomicU64::new(0) }; 6];

/// The diagnostics report's line of [`LANE_READS`].
#[cfg(feature = "diagnostics")]
pub(crate) fn lane_reads_report() {
    use std::sync::atomic::Ordering::Relaxed;
    let n = |k: usize| LANE_READS[k].load(Relaxed);
    tracing::debug!(
        "cross-lane reads as the console's, translated since the start: pixel programs reading within their \
         quads through quad operations (helper lanes included) {} ({} reads); compute programs sampling by \
         gradients from their quads {} ({} samples); compute programs permuting within each half of a wave of \
         64 {} ({} permutes)",
        n(0),
        n(1),
        n(2),
        n(3),
        n(4),
        n(5)
    );
}

/// The diagnostics report's line of [`LIVE_QUADS`].
#[cfg(feature = "diagnostics")]
pub(crate) fn live_quads_report() {
    use std::sync::atomic::Ordering::Relaxed;
    tracing::debug!(
        "pixel programs whose killed lanes go on with their quad (structure::live_quad_sources): {} \
         translated since the start, {} kills in them (each named in a line \"killed lanes go on \
         with their quad\")",
        LIVE_QUADS[0].load(Relaxed),
        LIVE_QUADS[1].load(Relaxed)
    );
}

#[cfg(test)]
mod stream_tests {
    use super::{subobject_data_size, subobject_end};

    #[test]
    fn stream_subobject_bounds_allow_only_missing_final_padding() {
        // Blend (336 padded, 332 read) and sample description (16 padded,
        // 12 read) may omit their final 4-byte alignment tail.
        assert_eq!(subobject_data_size(8, 336), 332);
        assert_eq!(subobject_data_size(17, 16), 12);
        assert_eq!(subobject_end(0, 336, 332, 336), Some(336));
        assert_eq!(subobject_end(0, 336, 332, 332), Some(332));
        assert_eq!(subobject_end(0, 16, 12, 12), Some(12));

        // Rasterizer's 48 bytes are its 4-byte type plus 44-byte data, not
        // trailing padding; other subobjects have no optional tail either.
        assert_eq!(subobject_data_size(10, 48), 48);
        assert_eq!(subobject_data_size(9, 8), 8);
        assert_eq!(subobject_end(0, 48, 48, 48), Some(48));
        assert_eq!(subobject_end(0, 8, 8, 8), Some(8));
        assert_eq!(subobject_end(8, 8, 8, 16), Some(16));

        // Partial padding is not enough to start another subobject.
        assert_eq!(subobject_end(0, 336, 332, 333), None);
        assert_eq!(subobject_end(0, 336, 332, 335), None);
        assert_eq!(subobject_end(0, 336, 332, 331), None);
        assert_eq!(subobject_end(0, 16, 12, 13), None);
        assert_eq!(subobject_end(0, 16, 12, 15), None);

        // Checked arithmetic still rejects wrapped offsets and ends.
        assert_eq!(subobject_end(usize::MAX, 8, 4, usize::MAX), None);
        assert_eq!(subobject_end(usize::MAX - 3, 8, 4, usize::MAX), None);
    }
}

#[cfg(test)]
mod skip_tests {
    use super::{parse_skip_groups, parse_skip_hashes};

    #[test]
    fn skip_groups_default_off_and_off_wins() {
        assert!(parse_skip_groups(None).is_empty());
        assert!(parse_skip_groups(Some("")).is_empty());
        assert!(parse_skip_groups(Some("off")).is_empty());
        assert!(parse_skip_groups(Some("ao,off")).is_empty());
    }

    #[test]
    fn skip_groups_safe_embeds_only_the_safe_set() {
        let all = parse_skip_groups(Some("safe"));
        // ao 21 + fogvol 19 + cloudbake 22 + farshadow 40 + cableshadow 6
        // + killfx 4 + sptrace 1 + sprays 7 + probegather 30, minus the
        // hashes two groups share (fogvol/cloudbake share two).
        assert_eq!(all.len(), 148);
        assert!(all.values().all(|every| *every == 0));
        // A cableshadow hash and an ao hash are in; unknown groups are not.
        assert_eq!(all.get("7eefb872d56bb1d8"), Some(&0));
        assert_eq!(all.get("070a5e1b3f1bd670"), Some(&0));
        assert!(parse_skip_groups(Some("water")).is_empty());
        assert!(parse_skip_groups(Some("shadow")).is_empty());
    }

    #[test]
    fn skip_groups_rates_and_least_runs_wins() {
        let all = parse_skip_groups(Some("ao%2,cloudbake%4"));
        assert_eq!(all.get("070a5e1b3f1bd670"), Some(&2));
        assert_eq!(all.get("0908c3a85098c08c"), Some(&4));
        // fogvol and cloudbake share 34d88edf583f3778: %4 over %2.
        let all = parse_skip_groups(Some("fogvol%2,cloudbake%4"));
        assert_eq!(all.get("34d88edf583f3778"), Some(&4));
        // A permanent naming beats any rate.
        let all = parse_skip_groups(Some("fogvol%2,cloudbake"));
        assert_eq!(all.get("34d88edf583f3778"), Some(&0));
    }

    #[test]
    fn skip_hashes_rates_prefixes_and_invalid() {
        let all = parse_skip_hashes(
            "0123456789abcdef, 0x0011223344556677\n%2\naaaaaaaaaaaaaaaa\n%0\nbbbbbbbbbbbbbbbb%4, not-a-hash",
            false,
        );
        assert_eq!(all.get("0123456789abcdef"), Some(&0));
        assert_eq!(all.get("0011223344556677"), Some(&0));
        assert_eq!(all.get("aaaaaaaaaaaaaaaa"), Some(&2));
        assert_eq!(all.get("bbbbbbbbbbbbbbbb"), Some(&4));
        assert_eq!(all.len(), 4);
    }
}
