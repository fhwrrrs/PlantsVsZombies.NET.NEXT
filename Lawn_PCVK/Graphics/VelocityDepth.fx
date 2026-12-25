// Actual matched primitive vertices, not optical-flow guesses or screen-wide zero vectors.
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
float2 PS(Out a):SV_Target0 {
    float alpha=SceneTexture.Sample(SceneSampler,a.UV).a*a.Tint.a;
    clip(alpha-(0.5f/255.0f));
    return a.Motion;
}
technique ActualMotion { pass { VertexShader=compile vs_6_0 VS(); PixelShader=compile ps_6_0 PS(); } }
