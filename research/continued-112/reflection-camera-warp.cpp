// Tests the exact production REFLECT_NEUTRAL_CONFIDENCE shader, not a rewritten model.
#include <windows.h>
#include <d3d12.h>
#include <d3dcompiler.h>
#include <dxgi1_4.h>
#include <wrl/client.h>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>
using Microsoft::WRL::ComPtr;
static void ck(HRESULT hr, const char* what) { if (FAILED(hr)) { std::fprintf(stderr,"%s: %08lx\n",what,(unsigned long)hr); throw std::runtime_error(what); } }
static D3D12_RESOURCE_DESC buf(UINT64 bytes) { D3D12_RESOURCE_DESC d{}; d.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER; d.Width=bytes; d.Height=d.DepthOrArraySize=d.MipLevels=1; d.SampleDesc.Count=1; d.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR; return d; }
static D3D12_RESOURCE_DESC tex(UINT w, UINT h, DXGI_FORMAT f, bool uav) { D3D12_RESOURCE_DESC d{}; d.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE2D; d.Width=w; d.Height=h; d.DepthOrArraySize=d.MipLevels=1; d.SampleDesc.Count=1; d.Format=f; if(uav)d.Flags=D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS; return d; }
static ComPtr<ID3D12Resource> make(ID3D12Device* dev,D3D12_HEAP_TYPE type,D3D12_RESOURCE_DESC d,D3D12_RESOURCE_STATES state) { D3D12_HEAP_PROPERTIES h{};h.Type=type;h.CreationNodeMask=h.VisibleNodeMask=1;ComPtr<ID3D12Resource> r; ck(dev->CreateCommittedResource(&h,D3D12_HEAP_FLAG_NONE,&d,state,nullptr,IID_PPV_ARGS(&r)),"resource");return r; }
static UINT bits(float f) { UINT q; std::memcpy(&q,&f,4);return q; }
int main(int argc,char**argv) { try {
    if(argc!=2)throw std::runtime_error("expected ambient_source.hlsl");
    std::ifstream file(argv[1],std::ios::binary);if(!file)throw std::runtime_error("source");
    std::string body((std::istreambuf_iterator<char>(file)),std::istreambuf_iterator<char>());
    std::string src="#define REFLECT\n#define REFLECT_NEUTRAL_CONFIDENCE\n#define HOLD 0.45\n#define FLOOR 0.15\n"+body;
    ComPtr<ID3DBlob> code, errors, sig;
    HRESULT hr=D3DCompile(src.data(),src.size(),"production reflect_light",nullptr,nullptr,"reflect_light","cs_5_1",0,0,&code,&errors);
    if(errors)std::fprintf(stderr,"%s",static_cast<const char*>(errors->GetBufferPointer()));ck(hr,"compile actual reflection shader");
    ck(D3DGetBlobPart(code->GetBufferPointer(),code->GetBufferSize(),D3D_BLOB_ROOT_SIGNATURE,0,&sig),"root blob");
    ComPtr<IDXGIFactory4> factory;ck(CreateDXGIFactory2(0,IID_PPV_ARGS(&factory)),"factory");
    ComPtr<IDXGIAdapter> warp;ck(factory->EnumWarpAdapter(IID_PPV_ARGS(&warp)),"WARP adapter");
    ComPtr<ID3D12Device> dev;ck(D3D12CreateDevice(warp.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&dev)),"WARP device");
    ComPtr<ID3D12RootSignature> root;ck(dev->CreateRootSignature(0,sig->GetBufferPointer(),sig->GetBufferSize(),IID_PPV_ARGS(&root)),"root");
    D3D12_COMPUTE_PIPELINE_STATE_DESC ps{};ps.pRootSignature=root.Get();ps.CS={code->GetBufferPointer(),code->GetBufferSize()};
    ComPtr<ID3D12PipelineState> pso;ck(dev->CreateComputePipelineState(&ps,IID_PPV_ARGS(&pso)),"actual WARP PSO");
    constexpr UINT cells=64*36, mean=(2*cells+1+25*cells)+12+2*320*180+80*45, ready=160*90*3;
    constexpr UINT64 cb=UINT64(mean+4)*16,pb=UINT64(ready+1)*16;
    auto cd=buf(cb),pd=buf(pb);cd.Flags=pd.Flags=D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS;
    auto c=make(dev.Get(),D3D12_HEAP_TYPE_DEFAULT,cd,D3D12_RESOURCE_STATE_COPY_DEST), p=make(dev.Get(),D3D12_HEAP_TYPE_DEFAULT,pd,D3D12_RESOURCE_STATE_COPY_DEST);
    auto init=make(dev.Get(),D3D12_HEAP_TYPE_UPLOAD,buf(cb+pb),D3D12_RESOURCE_STATE_GENERIC_READ);
    void* mapped=nullptr;ck(init->Map(0,nullptr,&mapped),"init map");std::memset(mapped,0,size_t(cb+pb));
    auto cp=static_cast<float*>(mapped);for(UINT k=0;k<3;++k)cp[4*cells+k]=cp[4*(mean+2)+k]=.4f;cp[4*cells+3]=cp[4*(mean+2)+3]=1.f;
    auto pt=reinterpret_cast<float*>(static_cast<char*>(mapped)+cb);
    for(UINT y=0;y<45;++y)for(UINT x=0;x<80;++x)for(UINT k=0;k<3;++k)pt[((y*80+x)*3+k)*4+3]=x<40?.05f:1.f;
    pt[ready*4]=1;pt[ready*4+1]=80;pt[ready*4+2]=45;init->Unmap(0,nullptr);
    auto dd=tex(64,36,DXGI_FORMAT_R32_FLOAT,false),rd=tex(32,18,DXGI_FORMAT_R32G32B32A32_FLOAT,true);
    auto depth=make(dev.Get(),D3D12_HEAP_TYPE_DEFAULT,dd,D3D12_RESOURCE_STATE_COPY_DEST), output=make(dev.Get(),D3D12_HEAP_TYPE_DEFAULT,rd,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    D3D12_PLACED_SUBRESOURCE_FOOTPRINT df{},rf{};UINT64 db=0,rb=0;dev->GetCopyableFootprints(&dd,0,1,0,&df,nullptr,nullptr,&db);dev->GetCopyableFootprints(&rd,0,1,0,&rf,nullptr,nullptr,&rb);
    auto upload=make(dev.Get(),D3D12_HEAP_TYPE_UPLOAD,buf(db),D3D12_RESOURCE_STATE_GENERIC_READ);
    auto readbackA=make(dev.Get(),D3D12_HEAP_TYPE_READBACK,buf(rb),D3D12_RESOURCE_STATE_COPY_DEST),readbackB=make(dev.Get(),D3D12_HEAP_TYPE_READBACK,buf(rb),D3D12_RESOURCE_STATE_COPY_DEST);
    ck(upload->Map(0,nullptr,&mapped),"depth map");std::memset(mapped,0,size_t(db));
    for(UINT y=0;y<36;++y){auto row=reinterpret_cast<float*>(static_cast<char*>(mapped)+y*df.Footprint.RowPitch);for(UINT x=0;x<64;++x)row[x]=(x>=8&&x<16)?0.f:(x<32?.5f:.02f);}
    upload->Unmap(0,nullptr);
    D3D12_DESCRIPTOR_HEAP_DESC hd{};hd.Type=D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;hd.NumDescriptors=2;hd.Flags=D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
    ComPtr<ID3D12DescriptorHeap> heap;ck(dev->CreateDescriptorHeap(&hd,IID_PPV_ARGS(&heap)),"heap");
    D3D12_SHADER_RESOURCE_VIEW_DESC sv{};sv.Format=dd.Format;sv.ViewDimension=D3D12_SRV_DIMENSION_TEXTURE2D;sv.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING;sv.Texture2D.MipLevels=1;
    auto dc=heap->GetCPUDescriptorHandleForHeapStart();dev->CreateShaderResourceView(depth.Get(),&sv,dc);auto dg=heap->GetGPUDescriptorHandleForHeapStart();
    auto step=dev->GetDescriptorHandleIncrementSize(hd.Type);auto uc=dc;uc.ptr+=step;auto ug=dg;ug.ptr+=step;D3D12_UNORDERED_ACCESS_VIEW_DESC uv{};uv.Format=rd.Format;uv.ViewDimension=D3D12_UAV_DIMENSION_TEXTURE2D;dev->CreateUnorderedAccessView(output.Get(),nullptr,&uv,uc);
    D3D12_COMMAND_QUEUE_DESC qd{};qd.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;ComPtr<ID3D12CommandQueue> queue;ck(dev->CreateCommandQueue(&qd,IID_PPV_ARGS(&queue)),"queue");
    ComPtr<ID3D12CommandAllocator> alloc;ck(dev->CreateCommandAllocator(qd.Type,IID_PPV_ARGS(&alloc)),"allocator");ComPtr<ID3D12GraphicsCommandList> list;ck(dev->CreateCommandList(0,qd.Type,alloc.Get(),pso.Get(),IID_PPV_ARGS(&list)),"list");
    auto barrier=[&](ID3D12Resource* r,D3D12_RESOURCE_STATES a,D3D12_RESOURCE_STATES b){D3D12_RESOURCE_BARRIER v{};v.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;v.Transition={r,D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,a,b};list->ResourceBarrier(1,&v);};
    list->CopyBufferRegion(c.Get(),0,init.Get(),0,cb);list->CopyBufferRegion(p.Get(),0,init.Get(),cb,pb);barrier(c.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);barrier(p.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
    D3D12_TEXTURE_COPY_LOCATION a{},b{};a.pResource=upload.Get();a.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;a.PlacedFootprint=df;b.pResource=depth.Get();b.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;list->CopyTextureRegion(&b,0,0,0,&a,nullptr);barrier(depth.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
    ID3D12DescriptorHeap* heaps[]={heap.Get()};list->SetDescriptorHeaps(1,heaps);list->SetComputeRootSignature(root.Get());list->SetComputeRootDescriptorTable(1,dg);list->SetComputeRootDescriptorTable(2,ug);list->SetComputeRootUnorderedAccessView(3,c->GetGPUVirtualAddress());list->SetComputeRootUnorderedAccessView(4,p->GetGPUVirtualAddress());
    std::array<UINT,40> words{};words[0]=bits(.75f);words[4]=bits(.1f);words[5]=bits(.45f);words[6]=64;words[7]=36;words[18]=bits(.25f);words[19]=bits(.57735027f);words[36]=bits(500.f);words[37]=bits(64.f/36.f);words[38]=1;
    auto run=[&](bool camera,ID3D12Resource* readback){words[17]=camera?1:0;list->SetComputeRoot32BitConstants(0,40,words.data(),0);list->Dispatch(4,3,1);barrier(output.Get(),D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE);D3D12_TEXTURE_COPY_LOCATION from{},to{};from.pResource=output.Get();from.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;to.pResource=readback;to.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;to.PlacedFootprint=rf;list->CopyTextureRegion(&to,0,0,0,&from,nullptr);barrier(output.Get(),D3D12_RESOURCE_STATE_COPY_SOURCE,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);};
    run(true,readbackA.Get());run(false,readbackB.Get());ck(list->Close(),"close");ID3D12CommandList* lists[]={list.Get()};queue->ExecuteCommandLists(1,lists);ComPtr<ID3D12Fence> fence;ck(dev->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"fence");ck(queue->Signal(fence.Get(),1),"signal");HANDLE event=CreateEvent(nullptr,FALSE,FALSE,nullptr);if(!event)throw std::runtime_error("event");ck(fence->SetEventOnCompletion(1,event),"completion");if(WaitForSingleObject(event,30000)!=WAIT_OBJECT_0)throw std::runtime_error("WARP timeout");CloseHandle(event);
    for(int mode=0;mode<2;++mode){auto* r=mode==0?readbackA.Get():readbackB.Get();ck(r->Map(0,nullptr,&mapped),"readback");for(UINT y=0;y<18;++y){auto row=reinterpret_cast<const float*>(static_cast<const char*>(mapped)+y*rf.Footprint.RowPitch);for(UINT x=0;x<32;++x)for(UINT k=0;k<3;++k){float v=row[x*4+k];if(!std::isfinite(v)||v<.1048f||v>.3002f)throw std::runtime_error("energy range");if((mode==1||(x>=4&&x<=7)||x>=20)&&std::abs(v-.3f)>.0002f)throw std::runtime_error("sky/missing camera/bright fallback changed");if(mode==0&&x>=1&&x<=2&&std::abs(v-.105f)>.0002f)throw std::runtime_error("dark receiver not attenuated");}}r->Unmap(0,nullptr);}
    std::puts("WARP exact reflection camera: dark receiver, reverse-Z clear sky, bright receiver and missing camera passed (3456 channel reads)");return 0;
}catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}}
