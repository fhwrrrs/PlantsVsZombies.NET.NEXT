Texture2D<float4> SceneTexture : register(t0);
SamplerState SceneSampler : register(s0);
struct PixelInput { float4 Position : SV_Position; float4 Color : COLOR0; float2 UV : TEXCOORD0; };
float4 EncodePixel(PixelInput input) : SV_Target0
{
    float3 v=saturate(SceneTexture.Sample(SceneSampler,input.UV).rgb);
    return float4(lerp(12.92f*v,1.055f*pow(v,1.0f/2.4f)-0.055f,step(0.0031308f,v)),1.0f);
}
technique Encode { pass { PixelShader=compile ps_6_0 EncodePixel(); } }
