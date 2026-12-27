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
    const std::string begin="// BEGIN Legacy rough probe guard",end="// END Legacy rough probe guard",luma="static const float3 LUMA_WEIGHTS =";
    auto a=h.find(begin),b=h.find(end),l=h.find(luma);
    if(a==h.npos||b==h.npos||l==h.npos||b<=a||h.find(begin,a+1)!=h.npos)throw std::runtime_error("missing unique production helper");
    auto z=h.find(';',l);if(z==h.npos)throw std::runtime_error("luma");
    return h.substr(l,z-l+1)+"\n"+h.substr(a,b-a);
}
int main(int argc,char**argv){try{
    if(argc!=3)throw std::runtime_error("expected narrow and wide NoRT HLSL paths");
    auto fn=actual(argv[1]);if(fn!=actual(argv[2]))throw std::runtime_error("layout helper differs");
    auto src=fn+R"HLSL(
RWStructuredBuffer<float4> result : register(u0);
[RootSignature("UAV(u0)")]
[numthreads(16,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
    float3 spec=4.0f,curSpec=8.0f,curDiff=8.0f,ref=0.1f;
    float rough=1.0f,confidence=1.0f;
    switch(id.x) {
    case 1: spec=10.0f;curDiff=9.0f;ref=0.45f; break;
    case 2: rough=0.60f; break;
    case 3: curDiff=0.3f; break;
    case 4: confidence=0.0f; break;
    case 5: ref=0.0f; break;
    case 6: ref=0.8f;curDiff=0.8f; break;
    case 7: rough=0.825f;curDiff=0.8f; break;
    case 8: spec=float3(8,4,2); break;
    case 9: spec=0.1f; break;
    case 10: spec=asfloat(0x7fc00000u);curSpec=8.0f; break;
    case 11: confidence=0.5f; break;
    case 12: ref=asfloat(0x7fc00000u);break;
    case 13: curDiff=asfloat(0x7fc00000u);break;
    case 14: spec=-1.0f;curSpec=0.06f;break;
    case 15: ref=0.02f;curDiff=0.1f;rough=0.99f;spec=12.0f;break;
    }
    float3 outSpec=guard_rough_probe_specular(spec,curSpec,curDiff,ref,rough,confidence);
    result[id.x]=float4(outSpec,dot(outSpec,LUMA_WEIGHTS));
}
)HLSL";
    ComPtr<ID3DBlob> code,errors,sig;HRESULT hr=D3DCompile(src.data(),src.size(),"actual rough specular guard",nullptr,nullptr,"main","cs_5_1",D3DCOMPILE_IEEE_STRICTNESS,0,&code,&errors);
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
    float expected[]={.2f,.9f,4,4,4,4,4,3.05f,.2f,.1f,.2f,2.1f,4,4,.06f,12.f+(0.04f-12.f)*((.99f-.65f)/.35f)*.125f};
    for(int i=0;i<16;++i){std::printf("case %d %.6f %.6f %.6f luma %.6f\n",i,v[4*i],v[4*i+1],v[4*i+2],v[4*i+3]);for(int k=0;k<4;++k)if(!std::isfinite(v[i*4+k]))throw std::runtime_error("non-finite result");if(std::abs(v[i*4+3]-expected[i])>.001f)throw std::runtime_error("luminance contract");}
    if(std::abs(v[8*4]-2*v[8*4+1])>.0005f||std::abs(v[8*4+1]-2*v[8*4+2])>.0005f)throw std::runtime_error("hue changed");
    rb->Unmap(0,nullptr);std::puts("WARP exact rough probe guard: 16 cases, 64 channel reads");return 0;
}catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
