// Full packaged 358a shader on WARP with synthetic constant source LUTs,
// real descriptor tables and 33^3 R16G16B16A16_FLOAT output. Not title capture.
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_4.h>
#include <wrl/client.h>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <vector>
using Microsoft::WRL::ComPtr;
static void ck(HRESULT hr,const char* what){
    if(FAILED(hr)){std::fprintf(stderr,"%s HRESULT=0x%08lx\n",what,(unsigned long)hr);throw std::runtime_error(what);}
}
static D3D12_RESOURCE_DESC buf(UINT64 bytes){
    D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;d.Width=bytes;
    d.Height=1;d.DepthOrArraySize=d.MipLevels=1;d.SampleDesc.Count=1;d.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;return d;
}
static D3D12_RESOURCE_DESC tex(UINT n,DXGI_FORMAT format,D3D12_RESOURCE_FLAGS flags=D3D12_RESOURCE_FLAG_NONE){
    D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE3D;d.Width=n;d.Height=n;
    d.DepthOrArraySize=(UINT16)n;d.MipLevels=1;d.SampleDesc.Count=1;d.Format=format;d.Flags=flags;
    return d;
}
static ComPtr<ID3D12Resource> make(ID3D12Device* d,D3D12_HEAP_TYPE type,const D3D12_RESOURCE_DESC& desc,D3D12_RESOURCE_STATES state){
    D3D12_HEAP_PROPERTIES h{};h.Type=type;h.CreationNodeMask=h.VisibleNodeMask=1;
    ComPtr<ID3D12Resource> r;ck(d->CreateCommittedResource(&h,D3D12_HEAP_FLAG_NONE,&desc,state,nullptr,IID_PPV_ARGS(&r)),"Create resource");return r;
}
static void upload(ID3D12Resource* r,const void* p,size_t bytes){
    void* dest=nullptr;D3D12_RANGE read{0,0};ck(r->Map(0,&read,&dest),"Map upload");
    std::memcpy(dest,p,bytes);D3D12_RANGE written{0,bytes};r->Unmap(0,&written);
}
static void transition(ID3D12GraphicsCommandList* l,ID3D12Resource* r,D3D12_RESOURCE_STATES from,D3D12_RESOURCE_STATES to){
    D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;b.Transition={r,D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,from,to};l->ResourceBarrier(1,&b);
}
static float half(uint16_t h){
    int sign=(h&0x8000)?-1:1;unsigned e=(h>>10)&31,m=h&1023;
    if(e==31)return m?std::nanf(""):sign*INFINITY;
    return sign*std::ldexp((float)(m+(e?1024:0)),e?(int)e-25:-24);
}
struct Gpu {
    ComPtr<ID3D12Device> d;ComPtr<ID3D12CommandQueue> q;ComPtr<ID3D12CommandAllocator> a;
    ComPtr<ID3D12GraphicsCommandList> l;ComPtr<ID3D12Fence> f;
    HANDLE event=nullptr;UINT64 fence=0;
    Gpu(){
        ComPtr<IDXGIFactory4> factory;ck(CreateDXGIFactory2(0,IID_PPV_ARGS(&factory)),"factory");
        ComPtr<IDXGIAdapter> warp;ck(factory->EnumWarpAdapter(IID_PPV_ARGS(&warp)),"WARP adapter");
        ck(D3D12CreateDevice(warp.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&d)),"WARP device");
        D3D12_FEATURE_DATA_SHADER_MODEL sm{D3D_SHADER_MODEL_6_6};
        ck(d->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL,&sm,sizeof(sm)),"SM6.6 probe");
        if(sm.HighestShaderModel<D3D_SHADER_MODEL_6_6)throw std::runtime_error("WARP lacks shader model 6.6");
        D3D12_COMMAND_QUEUE_DESC qd{};qd.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;
        ck(d->CreateCommandQueue(&qd,IID_PPV_ARGS(&q)),"queue");
        ck(d->CreateCommandAllocator(qd.Type,IID_PPV_ARGS(&a)),"allocator");
        ck(d->CreateCommandList(0,qd.Type,a.Get(),nullptr,IID_PPV_ARGS(&l)),"list");
        ck(l->Close(),"close initial list");ck(d->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&f)),"fence");
        event=CreateEvent(nullptr,FALSE,FALSE,nullptr);if(!event)throw std::runtime_error("event");
    }
    ~Gpu(){if(event)CloseHandle(event);}
    void begin(ID3D12PipelineState* pso=nullptr){ck(a->Reset(),"reset allocator");ck(l->Reset(a.Get(),pso),"reset list");}
    void submit(){
        ck(l->Close(),"close");ID3D12CommandList* lists[]={l.Get()};q->ExecuteCommandLists(1,lists);
        ck(q->Signal(f.Get(),++fence),"signal");ck(f->SetEventOnCompletion(fence,event),"completion");
        if(WaitForSingleObject(event,120000)!=WAIT_OBJECT_0)throw std::runtime_error("WARP timeout");
        ck(d->GetDeviceRemovedReason(),"WARP device removal");
    }
};
static ComPtr<ID3D12RootSignature> make_root(ID3D12Device* d){
    D3D12_ROOT_PARAMETER1 p[3]{};
    p[0].ParameterType=D3D12_ROOT_PARAMETER_TYPE_32BIT_CONSTANTS;p[0].Constants={0,0,12};p[0].ShaderVisibility=D3D12_SHADER_VISIBILITY_ALL;
    for(UINT i=1;i<3;++i){p[i].ParameterType=D3D12_ROOT_PARAMETER_TYPE_SRV;p[i].Descriptor={251+i,1,D3D12_ROOT_DESCRIPTOR_FLAG_DATA_STATIC_WHILE_SET_AT_EXECUTE};p[i].ShaderVisibility=D3D12_SHADER_VISIBILITY_ALL;}
    D3D12_STATIC_SAMPLER_DESC sampler{};sampler.Filter=D3D12_FILTER_MIN_MAG_MIP_LINEAR;
    sampler.AddressU=sampler.AddressV=sampler.AddressW=D3D12_TEXTURE_ADDRESS_MODE_CLAMP;
    sampler.ComparisonFunc=D3D12_COMPARISON_FUNC_ALWAYS;sampler.MaxLOD=D3D12_FLOAT32_MAX;sampler.MaxAnisotropy=1;
    sampler.ShaderVisibility=D3D12_SHADER_VISIBILITY_ALL;
    D3D12_VERSIONED_ROOT_SIGNATURE_DESC rs{};rs.Version=D3D_ROOT_SIGNATURE_VERSION_1_1;
    rs.Desc_1_1={3,p,1,&sampler,D3D12_ROOT_SIGNATURE_FLAG_CBV_SRV_UAV_HEAP_DIRECTLY_INDEXED};
    ComPtr<ID3DBlob> sig,err;HRESULT hr=D3D12SerializeVersionedRootSignature(&rs,&sig,&err);
    if(err)std::fprintf(stderr,"%s",(const char*)err->GetBufferPointer());ck(hr,"root signature serialization");
    ComPtr<ID3D12RootSignature> root;ck(d->CreateRootSignature(0,sig->GetBufferPointer(),sig->GetBufferSize(),IID_PPV_ARGS(&root)),"root signature");return root;
}
static std::vector<char> file(const char* path){
    std::ifstream f(path,std::ios::binary);if(!f)throw std::runtime_error("packaged DXIL missing");
    return {std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>()};
}
static constexpr UINT N=33;
static const float input[4][4]={{.2f,.21f,.22f,1.f},{.3f,.31f,.32f,1.f},{.4f,.41f,.42f,1.f},{.5f,.51f,.52f,1.f}};
static const float weights[][5]={{1,0,0,0,0},{1,0,0,0,.25f},{.5f,.5f,0,0,0},{0,1,0,0,0},{1,0,0,0,.00001f},{.999f,0,0,0,0},{0,0,0,0,0},{.25f,.25f,.25f,.25f,.5f}};
static double inv(double v){return .1800000072*std::exp2(14.*(v-.41837731))-.003104952164;}
static double reference(unsigned mode,unsigned coord,unsigned channel){
    const auto& w=weights[mode];double ramp=w[4];
    if(ramp==0&&w[0]==1&&w[1]==0&&w[2]==0&&w[3]==0)ramp=1;
    double v=.003105052048+ramp*inv(coord/32.);
    for(unsigned i=0;i<4;++i)v+=w[i]*inv(input[i][channel]);
    return std::log2(v)*.07142857462+.5950866938;
}
int main(int argc,char**argv){try{
    if(argc!=3)throw std::runtime_error("expected two exact packaged DXIL paths");
    Gpu g;auto root=make_root(g.d.Get());
    D3D12_DESCRIPTOR_HEAP_DESC hd{};hd.Type=D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;hd.NumDescriptors=6;hd.Flags=D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
    ComPtr<ID3D12DescriptorHeap> heap;ck(g.d->CreateDescriptorHeap(&hd,IID_PPV_ARGS(&heap)),"direct-indexed heap");
    const UINT inc=g.d->GetDescriptorHandleIncrementSize(hd.Type);
    auto handle=[&](UINT i){auto h=heap->GetCPUDescriptorHandleForHeapStart();h.ptr+=SIZE_T(i)*inc;return h;};
    std::array<ComPtr<ID3D12Resource>,4> source,staging;
    g.begin();
    for(UINT i=0;i<4;++i){
        auto desc=tex(1,DXGI_FORMAT_R32G32B32A32_FLOAT);
        source[i]=make(g.d.Get(),D3D12_HEAP_TYPE_DEFAULT,desc,D3D12_RESOURCE_STATE_COPY_DEST);
        D3D12_PLACED_SUBRESOURCE_FOOTPRINT fp{};UINT64 total=0;
        g.d->GetCopyableFootprints(&desc,0,1,0,&fp,nullptr,nullptr,&total);
        staging[i]=make(g.d.Get(),D3D12_HEAP_TYPE_UPLOAD,buf(total),D3D12_RESOURCE_STATE_GENERIC_READ);
        upload(staging[i].Get(),input[i],sizeof(input[i]));
        D3D12_TEXTURE_COPY_LOCATION dst{};dst.pResource=source[i].Get();dst.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
        D3D12_TEXTURE_COPY_LOCATION src{};src.pResource=staging[i].Get();src.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;src.PlacedFootprint=fp;
        g.l->CopyTextureRegion(&dst,0,0,0,&src,nullptr);
        transition(g.l.Get(),source[i].Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
        D3D12_SHADER_RESOURCE_VIEW_DESC sv{};sv.Format=desc.Format;sv.ViewDimension=D3D12_SRV_DIMENSION_TEXTURE3D;
        sv.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING;sv.Texture3D.MipLevels=1;
        g.d->CreateShaderResourceView(source[i].Get(),&sv,handle(i));
    }
    g.submit();
    auto outdesc=tex(N,DXGI_FORMAT_R16G16B16A16_FLOAT,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
    auto out=make(g.d.Get(),D3D12_HEAP_TYPE_DEFAULT,outdesc,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    D3D12_UNORDERED_ACCESS_VIEW_DESC uv{};uv.Format=outdesc.Format;uv.ViewDimension=D3D12_UAV_DIMENSION_TEXTURE3D;uv.Texture3D.WSize=N;
    g.d->CreateUnorderedAccessView(out.Get(),nullptr,&uv,handle(4));
    D3D12_PLACED_SUBRESOURCE_FOOTPRINT outfp{};UINT64 total=0;UINT rows=0;
    g.d->GetCopyableFootprints(&outdesc,0,1,0,&outfp,&rows,nullptr,&total);
    if(rows!=N||outfp.Footprint.Depth!=N)throw std::runtime_error("unexpected 3D footprint");
    auto read=make(g.d.Get(),D3D12_HEAP_TYPE_READBACK,buf(total),D3D12_RESOURCE_STATE_COPY_DEST);
    auto cb=make(g.d.Get(),D3D12_HEAP_TYPE_UPLOAD,buf(2704),D3D12_RESOURCE_STATE_GENERIC_READ);
    D3D12_SHADER_RESOURCE_VIEW_DESC raw{};raw.Format=DXGI_FORMAT_R32_TYPELESS;raw.ViewDimension=D3D12_SRV_DIMENSION_BUFFER;
    raw.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING;raw.Buffer.NumElements=2704/4;raw.Buffer.Flags=D3D12_BUFFER_SRV_FLAG_RAW;
    g.d->CreateShaderResourceView(cb.Get(),&raw,handle(5));
    uint32_t slots[18]{};slots[3]=0;slots[0]=1;slots[7]=2;slots[10]=3;slots[16]=4;slots[17]=5;
    auto table=make(g.d.Get(),D3D12_HEAP_TYPE_UPLOAD,buf(sizeof(slots)),D3D12_RESOURCE_STATE_GENERIC_READ);upload(table.Get(),slots,sizeof(slots));
    auto shifts=make(g.d.Get(),D3D12_HEAP_TYPE_UPLOAD,buf(sizeof(slots)),D3D12_RESOURCE_STATE_GENERIC_READ);
    uint32_t zero[18]{};upload(shifts.Get(),zero,sizeof(zero));
    for(int variant=1;variant<=2;++variant){
        auto dxil=file(argv[variant]);D3D12_COMPUTE_PIPELINE_STATE_DESC ps{};ps.pRootSignature=root.Get();ps.CS={dxil.data(),dxil.size()};
        ComPtr<ID3D12PipelineState> pso;ck(g.d->CreateComputePipelineState(&ps,IID_PPV_ARGS(&pso)),"exact packaged LUT358 pipeline");
        for(unsigned mode=0;mode<sizeof(weights)/sizeof(weights[0]);++mode){
            float constants[2704/4]{};
            for(unsigned i=0;i<4;++i)constants[i*4]=weights[mode][i];
            constants[256/4]=weights[mode][4];constants[1824/4]=1.f/32.f;
            for(unsigned i=0;i<4;++i){constants[2448/4+i*4]=32.f/33.f;constants[2448/4+i*4+1]=1.f/66.f;}
            upload(cb.Get(),constants,sizeof(constants));
            g.begin(pso.Get());
            ID3D12DescriptorHeap* heaps[]={heap.Get()};g.l->SetDescriptorHeaps(1,heaps);g.l->SetComputeRootSignature(root.Get());
            uint32_t ud[12]{};g.l->SetComputeRoot32BitConstants(0,12,ud,0);
            g.l->SetComputeRootShaderResourceView(1,table->GetGPUVirtualAddress());g.l->SetComputeRootShaderResourceView(2,shifts->GetGPUVirtualAddress());
            g.l->Dispatch((N+7)/8,(N+7)/8,N);
            transition(g.l.Get(),out.Get(),D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE);
            D3D12_TEXTURE_COPY_LOCATION dst{};dst.pResource=read.Get();dst.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;dst.PlacedFootprint=outfp;
            D3D12_TEXTURE_COPY_LOCATION src{};src.pResource=out.Get();src.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
            g.l->CopyTextureRegion(&dst,0,0,0,&src,nullptr);
            transition(g.l.Get(),out.Get(),D3D12_RESOURCE_STATE_COPY_SOURCE,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);g.submit();
            D3D12_RANGE readRange{0,SIZE_T(total)};void* m=nullptr;ck(read->Map(0,&readRange,&m),"LUT readback");
            float minr=1.e9f,maxr=-1.e9f;double maxerr=0;
            for(unsigned z=0;z<N;++z)for(unsigned y=0;y<N;++y)for(unsigned x=0;x<N;++x){
                const unsigned coords[]={x,y,z};
                const auto* px=(const uint16_t*)((const char*)m+outfp.Offset+(size_t(z)*rows+y)*outfp.Footprint.RowPitch+x*8);
                for(unsigned k=0;k<4;++k){
                    const double expected=k==3?1.:reference(mode,coords[k],k);float actual=half(px[k]);const double diff=std::abs(actual-expected);
                    if(!std::isfinite(actual)||!std::isfinite(expected)||diff>.0015){std::fprintf(stderr,"variant=%d mode=%u xyz=%u,%u,%u ch=%u actual=%.8g expected=%.8g\n",variant,mode,x,y,z,k,actual,expected);throw std::runtime_error("LUT output contract");}
                    if(diff>maxerr)maxerr=diff;
                    if(!k){if(actual<minr)minr=actual;if(actual>maxr)maxr=actual;}
                }
            }
            D3D12_RANGE none{0,0};read->Unmap(0,&none);
            if(mode==0&&maxr-minr<.2f)throw std::runtime_error("observed pattern did not restore a varying ramp");
            if((mode==2||mode==3||mode==5||mode==6)&&maxr-minr>.0015f)throw std::runtime_error("unmatched zero-weight mix changed");
            std::printf("variant=%d case=%u R_range=%.6f max_abs_error=%.8g\n",variant,mode,maxr-minr,maxerr);
        }
    }
    std::puts("WARP full packaged LUT358: 2 layouts, 8 cases each, 574992 texels, 2299968 channel reads; synthetic, no title integration");return 0;
}catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
