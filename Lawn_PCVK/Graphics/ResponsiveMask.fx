// Unjittered responsive mask exclusively for visible invalid/ambiguous motion.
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
    float Reactive : TEXCOORD2;
    float4 Tint : COLOR0;
};
Out VS(In a) {
    Out o; o.Position=mul(float4(a.Position,1),Projection);o.UV=a.UV;
    o.Reactive=a.Reactive;o.Tint=a.Tint;return o;
}
float PS(Out a):SV_Target0 {
    float alpha=SceneTexture.Sample(SceneSampler,a.UV).a*a.Tint.a;
    clip(alpha-(0.5f/255.0f));
    // Real stationary RTX proof: blanket fractional-edge RPM canceled temporal
    // accumulation and made even the background shake. Only triangles with invalid
    // correspondence may mark covered pixels reactive. A valid fully opaque pixel
    // hides any earlier unknown surface; a partially covered valid pixel must not
    // erase possible invalid motion still visible underneath it.
    if(a.Reactive<0.5f){
        clip(alpha-0.9999f);
        return 0.0f;
    }
    return 1.0f;
}
technique ActualCoverage { pass { VertexShader=compile vs_6_0 VS(); PixelShader=compile ps_6_0 PS(); } }
