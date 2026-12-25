// Fixed, gamma-encoded game capture interpreted as a static image plane.
// Decode the four sRGB texels before bilinear sampling. Offset is in input-pixel units.
Texture2D<float4> SceneTexture : register(t0);
SamplerState SceneSampler : register(s0);
cbuffer StudyParameters : register(b0) { float4 JitterSize; };
struct PixelInput { float4 Position : SV_Position; float4 Color : COLOR0; float2 UV : TEXCOORD0; };
float3 Decode(float3 v) { return lerp(v / 12.92f, pow((max(v,0.0f)+0.055f)/1.055f,2.4f),step(0.04045f,v)); }
// MonoGame 3.8.6.1 Vulkan MGFX compiler omits standalone t0 layout binding.
// SampleLevel with matching s0 generates the actual combined-image sampler descriptor.
// Read exact clamped texel centers (PointClamp), still decode each texel BEFORE interpolation.
float3 At(int2 ij) {
    float2 uv=(float2(clamp(ij,int2(0,0),int2(JitterSize.zw)-1))+0.5f)/JitterSize.zw;
    return Decode(SceneTexture.SampleLevel(SceneSampler,uv,0).rgb);
}
float4 LinearPixel(PixelInput input) : SV_Target0
{
    float2 p=input.UV*JitterSize.zw-0.5f+JitterSize.xy;
    int2 q=int2(floor(p)); float2 t=frac(p);
    float3 rgb=lerp(lerp(At(q),At(q+int2(1,0)),t.x),lerp(At(q+int2(0,1)),At(q+int2(1,1)),t.x),t.y);
    return float4(rgb,1.0f);
}
technique Linearize { pass { PixelShader=compile ps_6_0 LinearPixel(); } }
