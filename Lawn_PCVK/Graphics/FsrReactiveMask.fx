// AMD FSR3.1 reactive coverage: actual invalid corresponding surface or
// moving fractional coverage. Premultiplied red tracks compose correctly
// in R8_UNORM; stable ordinary sprite edges are not blanket reactive.
Texture2D<float4> SceneTexture : register(t0);
SamplerState SceneSampler : register(s0);
cbuffer StudyProjection : register(b0) { float4x4 Projection; };
struct In {
    float3 Position : POSITION0;
    float2 UV : TEXCOORD0;
    float2 Motion : TEXCOORD1;
    float Reactive : TEXCOORD2;
    float4 Tint : COLOR0;
};
struct Out {
    float4 Position : SV_Position;
    float2 UV : TEXCOORD0;
    float2 Motion : TEXCOORD1;
    float Reactive : TEXCOORD2;
    float4 Tint : COLOR0;
};
Out VS(In a) {
    Out o; o.Position=mul(float4(a.Position,1),Projection);o.UV=a.UV;
    o.Motion=a.Motion;o.Reactive=a.Reactive;o.Tint=a.Tint;return o;
}
float4 PS(Out a):SV_Target0 {
    float alpha=saturate(SceneTexture.Sample(SceneSampler,a.UV).a*a.Tint.a);
    clip(alpha-(0.5f/255.0f));
    bool invalid=a.Reactive>=0.5f;
    bool movingFraction=alpha<0.9999f && dot(a.Motion,a.Motion)>0.000001f;
    // Premultiplied alpha blending: R=0.9*coverage for reactive contribution,
    // inherited underlay is attenuated by 1-coverage. End result bounded 0..0.9
    // (up to R8 rounding). Opaque valid coverage clears hidden unknown pixels.
    return float4((invalid||movingFraction)?0.9f*alpha:0.0f,0,0,alpha);
}
technique FsrActualReactive { pass { VertexShader=compile vs_6_0 VS(); PixelShader=compile ps_6_0 PS(); } }
