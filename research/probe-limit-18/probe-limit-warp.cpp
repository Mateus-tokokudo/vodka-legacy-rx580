// WARP tests the exact pure limit_probe_light helper from ambient.rs.
// Does not claim actual title lighting or FPS.
#include <windows.h>
#include <d3d12.h>
#include <d3dcompiler.h>
#include <dxgi1_4.h>
#include <wrl/client.h>
#include <cmath>
#include <algorithm>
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
    std::ifstream f(path,std::ios::binary);if(!f)throw std::runtime_error("production ambient source");
    std::string h((std::istreambuf_iterator<char>(f)),std::istreambuf_iterator<char>());
    auto extract=[&](const std::string& begin,const std::string& end) {
        auto a=h.find(begin);if(a==h.npos||h.find(begin,a+1)!=h.npos)throw std::runtime_error("missing unique production helper");
        auto b=h.find(end,a);if(b==h.npos)throw std::runtime_error("unterminated production helper");
        return h.substr(a,b-a+end.size())+"\n";
    };
    return extract("static const float3 LUMA =",";")+extract("bool finite3(float3 v)","}")+
        extract("float3 limit_probe_light(","\n}");
}
int main(int argc,char**argv){try{
    if(argc!=3)throw std::runtime_error("expected ambient.rs and legacy|preserve");
    std::string mode=argv[2];if(mode!="legacy"&&mode!="preserve")throw std::runtime_error("mode");
    bool preserve=mode=="preserve";
    auto src=std::string(preserve?"#define PRESERVE_NORT_PROBE_LIGHT\n":"")+actual(argv[1])+R"HLSL(
RWStructuredBuffer<float4> result : register(u0);
[RootSignature("UAV(u0)")]
[numthreads(16,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
    float3 was=float3(2,1,.5), found=float3(.1,.2,.3);
    float ceiling=2; uint no_ray=1;
    switch(id.x){
    case 1: no_ray=0;break;
    case 2: was=float3(.01,.02,.03);break;
    case 3: was=float3(-2,1,-.5);break;
    case 4: was=asfloat(0x7fc00000u);break;
    case 5: was=asfloat(0x7f800000u);break;
    case 6: found=0;break;
    case 7: found=0;no_ray=0;break;
    case 8: ceiling=.5;break;
    case 9: was=float3(8,4,2);found=float3(16,16,16);break;
    case 10: was=float3(65408,1,2);break;
    case 11: was=0;break;
    case 12: no_ray=0;was=float3(.01,.02,.03);break;
    case 13: no_ray=0;was=asfloat(0x7fc00000u);break;
    case 14: no_ray=0;ceiling=.5;break;
    case 15: ceiling=0;break;
    }
    float3 v=limit_probe_light(was,found,ceiling,no_ray);
    result[id.x]=float4(v,dot(v,LUMA));
}
)HLSL";
    ComPtr<ID3DBlob> code,errors,sig;HRESULT hr=D3DCompile(src.data(),src.size(),"actual probe limit",nullptr,nullptr,"main","cs_5_1",D3DCOMPILE_IEEE_STRICTNESS,0,&code,&errors);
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
    const float base[16][3]={{2,1,.5f},{2,1,.5f},{.01f,.02f,.03f},{0,1,0},{0,0,0},{0,0,0},{2,1,.5f},{2,1,.5f},{2,1,.5f},{8,4,2},{65408,1,2},{0,0,0},{.01f,.02f,.03f},{0,0,0},{2,1,.5f},{2,1,.5f}};
    const float luma[3]={.2126f,.7152f,.0722f};
    for(int i=0;i<16;++i){
        bool rt=i==1||i==7||i==12||i==13||i==14;
        float ceiling=i==8||i==14?.5f:i==15?0.f:2.f;
        float found[3]={.1f,.2f,.3f};if(i==6||i==7)found[0]=found[1]=found[2]=0;if(i==9)found[0]=found[1]=found[2]=16;
        float fl=0,wl=0;for(int k=0;k<3;++k){fl+=found[k]*luma[k];wl+=base[i][k]*luma[k];}
        float expected[4]={0,0,0,0};
        for(int k=0;k<3;++k) {
            expected[k]=rt?base[i][k]*(std::min)(1.f,(std::max)(fl*ceiling,1e-6f)/(std::max)(wl,1e-6f)):preserve?base[i][k]:(std::min)(base[i][k],found[k]*(std::min)(ceiling,1.5f));
            expected[3]+=expected[k]*luma[k];
        }
        for(int k=0;k<4;++k)if(!std::isfinite(v[i*4+k])||std::abs(v[i*4+k]-expected[k])>(std::max)(.0001f,std::abs(expected[k])*.00001f))throw std::runtime_error("probe limit readback mismatch");
        std::printf("%s case %d %.6f %.6f %.6f luma %.6f\n",mode.c_str(),i,v[4*i],v[4*i+1],v[4*i+2],v[4*i+3]);
    }
    rb->Unmap(0,nullptr);std::printf("WARP exact probe limit %s: 16 cases, 64 channel reads\n",mode.c_str());return 0;
}catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
