//! Immediate samplers: the console's four sampler words (the GPU's public
//! `SQ_IMG_SAMP_WORD0-3` layout) as a D3D12 static sampler.
//!
//! Word 0: address modes x, y, z (bits 0-8, 3 each), log2 of the maximum
//! anisotropy (9-11), comparison function (12-14), reduction (29-30: 0
//! filtering, 1 minimum, 2 maximum). Word 1: minimum and maximum LOD
//! (0-11, 12-23, unsigned 4.8). Word 2: LOD bias (0-13, signed 5.8),
//! magnification and minification filters (20-21, 22-23: point, linear,
//! anisotropic point, anisotropic linear), mip filter (26-27: none, point,
//! linear). Word 3: border colour (30-31: transparent black, opaque black,
//! opaque white, custom).
//!
//! Comparison is the sampling instruction's, not the sampler's: the console
//! encodes a comparison function in every sampler (D3D's default, less or
//! equal, when unused).

/// A static sampler in D3D12 terms; the integers are the `D3D12_FILTER`,
/// `D3D12_TEXTURE_ADDRESS_MODE`, `D3D12_COMPARISON_FUNC` and
/// `D3D12_STATIC_BORDER_COLOR` values.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct StaticSampler {
    pub filter: u32,
    /// U, V, W.
    pub address: [u32; 3],
    pub mip_lod_bias: f32,
    pub max_anisotropy: u32,
    pub comparison: u32,
    pub border: u32,
    pub min_lod: f32,
    pub max_lod: f32,
}

// The floats come from fixed-point fields: never NaN.
impl Eq for StaticSampler {}

/// `LARP_MIP_BIAS`: an opt-in offset added to every mip-filtered
/// sampler's LOD bias (technique from Acontese AMD Legacy,
/// baianoleek2/acontese-amd-legacy, GPL-3.0-or-later). Positive values
/// sample coarser mips: less texture bandwidth and streaming pressure
/// on Polaris at the cost of blur; negative values sharpen an
/// upscaled image at the cost of bandwidth. Unset or unparsable is
/// 0 (the title's own bias, unchanged); the value is clamped to
/// -2..=4. Part of the translation, so the shader cache keys on it
/// ([`crate::SWITCHES`]) and changing it recompiles shaders.
pub fn mip_bias_offset() -> f32 {
    static OFFSET: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
    *OFFSET.get_or_init(|| parse_mip_bias(std::env::var("LARP_MIP_BIAS").ok().as_deref()))
}

fn parse_mip_bias(text: Option<&str>) -> f32 {
    text.and_then(|v| v.trim().parse::<f32>().ok())
        .filter(|v| v.is_finite())
        .map_or(0.0, |v| v.clamp(-2.0, 4.0))
}

impl StaticSampler {
    /// Decodes the four sampler words.
    pub fn from_words(w: [u32; 4]) -> Self {
        let bits = |word: u32, at: u32, n: u32| word >> at & ((1 << n) - 1);
        // wrap, mirror, clamp, mirror once; the half-border modes have no
        // D3D form and become their nearest.
        let address = |m: u32| [1, 2, 3, 5, 3, 5, 4, 5][m as usize];
        let (mag, min, mip) = (bits(w[2], 20, 2), bits(w[2], 22, 2), bits(w[2], 26, 2));
        let reduction = match bits(w[0], 29, 2) {
            1 => 2,
            2 => 3,
            _ => 0,
        };
        let filter = if mag >= 2 || min >= 2 {
            0x55 | reduction << 7
        } else {
            (min & 1) << 4 | (mag & 1) << 2 | u32::from(mip == 2) | reduction << 7
        };
        let lod = |v: u32| v as f32 / 256.0;
        // Without a mip filter the base level is sampled.
        let (min_lod, max_lod) = if mip == 0 {
            (0.0, 0.0)
        } else {
            (lod(bits(w[1], 0, 12)), lod(bits(w[1], 12, 12)))
        };
        StaticSampler {
            filter,
            address: [0, 3, 6].map(|at| address(bits(w[0], at, 3))),
            // Without a mip filter there is no mip to bias.
            mip_lod_bias: ((bits(w[2], 0, 14) << 18) as i32 >> 18) as f32 / 256.0
                + if mip == 0 { 0.0 } else { mip_bias_offset() },
            max_anisotropy: 1 << bits(w[0], 9, 3).min(4),
            comparison: bits(w[0], 12, 3) + 1,
            // shortcut: a custom border colour (type 3, a table entry) becomes
            // transparent black; upgrade when a title uses one.
            border: bits(w[3], 30, 2) % 3,
            min_lod,
            max_lod,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::parse_mip_bias;

    #[test]
    fn mip_bias_parses_and_clamps() {
        assert_eq!(parse_mip_bias(None), 0.0);
        assert_eq!(parse_mip_bias(Some("")), 0.0);
        assert_eq!(parse_mip_bias(Some("auto")), 0.0);
        assert_eq!(parse_mip_bias(Some(" 0.5 ")), 0.5);
        assert_eq!(parse_mip_bias(Some("-1")), -1.0);
        assert_eq!(parse_mip_bias(Some("99")), 4.0);
        assert_eq!(parse_mip_bias(Some("-99")), -2.0);
        assert_eq!(parse_mip_bias(Some("inf")), 0.0);
        assert_eq!(parse_mip_bias(Some("NaN")), 0.0);
    }
}
