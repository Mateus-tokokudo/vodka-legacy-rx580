// WARP tests the exact pure helper extracted from the new NoRT shader, rather
// than a separate shader implementation. It does not assert game integration.
#include <windows.h>
#include <d3d12.h>
#include <d3dcompiler.h>
#include <dxgi1_4.h>
#include <wrl/client.h>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
using Microsoft::WRL::ComPtr;
static void ck(HRESULT hr,const char* what) {if(FAILED(hr)){std::fprintf(stderr,"%s: %08lx\n",what,(unsigned long)hr);throw std::runtime_error(what);}}
static D3D12_RESOURCE_DESC buf(UINT64 bytes,bool uav=false) {D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;d.Width=bytes;d.Height=d.DepthOrArraySize=d.MipLevels=1;d.SampleDesc.Count=1;d.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;if(uav)d.Flags=D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS;return d;}
static ComPtr<ID3D12Resource> make(ID3D12Device* dev,D3D12_HEAP_TYPE type,D3D12_RESOURCE_DESC d,D3D12_RESOURCE_STATES state){D3D12_HEAP_PROPERTIES h{};h.Type=type;h.CreationNodeMask=h.VisibleNodeMask=1;ComPtr<ID3D12Resource> r;ck(dev->CreateCommittedResource(&h,D3D12_HEAP_FLAG_NONE,&d,state,nullptr,IID_PPV_ARGS(&r)),"resource");return r;}
static std::string actual(const char* path) {
    std::ifstream f(path,std::ios::binary);if(!f)throw std::runtime_error("production HLSL source");
    std::string h((std::istreambuf_iterator<char>(f)),std::istreambuf_iterator<char>());
    const std::string begin="// BEGIN Legacy FinalGather rough primary lobe",end="// END Legacy FinalGather rough primary lobe";
    auto a=h.find(begin),b=h.find(end);
    if(a==h.npos||b==h.npos||b<=a||h.find(begin,a+1)!=h.npos)throw std::runtime_error("missing unique production helper");
    const std::string call="outSpec1Tex[pix] = float4(gather_rough_primary(specRGB * aoScale, rSq), 0.0f);";
    if(h.find(call)==h.npos)throw std::runtime_error("production primary lobe does not call helper");
    return h.substr(a,b-a);
}
int main(int argc,char**argv){try{
    if(argc!=3)throw std::runtime_error("expected narrow and wide NoRT HLSL paths");
    auto fn=actual(argv[1]);if(fn!=actual(argv[2]))throw std::runtime_error("layout helper differs");
    auto src=fn+R"HLSL(
RWStructuredBuffer<float4> result : register(u0);
[RootSignature("UAV(u0)")]
[numthreads(16,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
    float3 spec=4.0f;
    float rough=0.88f*0.88f;
    switch(id.x) {
    case 1: rough=0.873f*0.873f; break;
    case 2: rough=0.4624f; break;
    case 3: rough=0.584f; break;
    case 4: rough=0.7056f; break;
    case 5: rough=0.36f; break;
    case 6: rough=0.775f*0.775f; break;
    case 7: rough=0.81f; spec=float3(12,8,4); break;
    case 8: rough=-1.0f; break;
    case 9: rough=0.0f; break;
    case 10: rough=asfloat(0x7fc00000u); break;
    case 11: rough=0.49f; break;
    case 12: rough=0.83f*0.83f; break;
    case 13: spec=0.0f; rough=0.584f; break;
    case 14: spec=asfloat(0x7fc00000u); rough=0.8f; break;
    case 15: spec=float3(12,8,4);rough=0.584f; break;
    }
    float3 outSpec=gather_rough_primary(spec,rough);
    result[id.x]=float4(outSpec,dot(outSpec,float3(0.2126f,0.7152f,0.0722f)));
}
)HLSL";
    ComPtr<ID3DBlob> code,errors,sig;HRESULT hr=D3DCompile(src.data(),src.size(),"actual FinalGather rough primary",nullptr,nullptr,"main","cs_5_1",D3DCOMPILE_IEEE_STRICTNESS,0,&code,&errors);
    if(errors)std::fprintf(stderr,"%s",static_cast<const char*>(errors->GetBufferPointer()));ck(hr,"compile production helper");
    ck(D3DGetBlobPart(code->GetBufferPointer(),code->GetBufferSize(),D3D_BLOB_ROOT_SIGNATURE,0,&sig),"root blob");
    ComPtr<IDXGIFactory4> factory;ck(CreateDXGIFactory2(0,IID_PPV_ARGS(&factory)),"factory");
    ComPtr<IDXGIAdapter> warp;ck(factory->EnumWarpAdapter(IID_PPV_ARGS(&warp)),"WARP adapter");
    ComPtr<ID3D12Device> dev;ck(D3D12CreateDevice(warp.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&dev)),"WARP device");
    ComPtr<ID3D12RootSignature> root;ck(dev->CreateRootSignature(0,sig->GetBufferPointer(),sig->GetBufferSize(),IID_PPV_ARGS(&root)),"root");
    D3D12_COMPUTE_PIPELINE_STATE_DESC ps{};ps.pRootSignature=root.Get();ps.CS={code->GetBufferPointer(),code->GetBufferSize()};
    ComPtr<ID3D12PipelineState> pso;ck(dev->CreateComputePipelineState(&ps,IID_PPV_ARGS(&pso)),"PSO");
    auto output=make(dev.Get(),D3D12_HEAP_TYPE_DEFAULT,buf(16*16,true),D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    auto rb=make(dev.Get(),D3D12_HEAP_TYPE_READBACK,buf(16*16),D3D12_RESOURCE_STATE_COPY_DEST);
    D3D12_COMMAND_QUEUE_DESC qd{};qd.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;ComPtr<ID3D12CommandQueue> q;ck(dev->CreateCommandQueue(&qd,IID_PPV_ARGS(&q)),"queue");
    ComPtr<ID3D12CommandAllocator> a;ck(dev->CreateCommandAllocator(qd.Type,IID_PPV_ARGS(&a)),"allocator");
    ComPtr<ID3D12GraphicsCommandList> l;ck(dev->CreateCommandList(0,qd.Type,a.Get(),pso.Get(),IID_PPV_ARGS(&l)),"list");
    l->SetComputeRootSignature(root.Get());l->SetComputeRootUnorderedAccessView(0,output->GetGPUVirtualAddress());l->Dispatch(1,1,1);
    D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;b.Transition={output.Get(),D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE};l->ResourceBarrier(1,&b);
    l->CopyBufferRegion(rb.Get(),0,output.Get(),0,16*16);
    ck(l->Close(),"close");ID3D12CommandList* lists[]={l.Get()};q->ExecuteCommandLists(1,lists);
    ComPtr<ID3D12Fence> fence;ck(dev->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"fence");ck(q->Signal(fence.Get(),1),"signal");
    HANDLE ev=CreateEvent(nullptr,FALSE,FALSE,nullptr);if(!ev)throw std::runtime_error("event");ck(fence->SetEventOnCompletion(1,ev),"completion");
    if(WaitForSingleObject(ev,30000)!=WAIT_OBJECT_0)throw std::runtime_error("timeout");CloseHandle(ev);
    void* mapped=nullptr;ck(rb->Map(0,nullptr,&mapped),"readback");auto v=static_cast<const float*>(mapped);
    const auto weight=[](float r) {
        if(!std::isfinite(r)||r<=0.4624f)return 1.f;
        if(r>=0.7056f)return 0.f;
        const float t=(r-0.4624f)/0.2432f;
        return 1.f-t*t*(3.f-2.f*t);
    };
    const float nan=std::nanf("");
    const float rs[]={.88f*.88f,.873f*.873f,.4624f,.584f,.7056f,.36f,.775f*.775f,.81f,-1.f,0.f,nan,.49f,.83f*.83f,.584f,.8f,.584f};
    for(int i=0;i<16;++i) {
        float ex[3]={4.f,4.f,4.f};
        if(i==7||i==15){ex[0]=12.f;ex[1]=8.f;ex[2]=4.f;}
        if(i==13||i==14){ex[0]=ex[1]=ex[2]=0.f;}
        for(float &x:ex)x*=weight(rs[i]);
        const float y=0.2126f*ex[0]+0.7152f*ex[1]+0.0722f*ex[2];
        for(int k=0;k<4;++k) {
            float expected=k==3?y:ex[k];
            if(!std::isfinite(v[4*i+k])||std::abs(v[4*i+k]-expected)>.001f)throw std::runtime_error("primary lobe readback contract");
        }
    }
    if(std::abs(v[15*4]-6.f)>.001f||std::abs(v[15*4+1]-4.f)>.001f||std::abs(v[15*4+2]-2.f)>.001f)throw std::runtime_error("hue changed");
    rb->Unmap(0,nullptr);std::puts("WARP exact FinalGather primary lobe: 16 cases, 64 channel reads");return 0;
}catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
