VARYING vec3 posicaoMundo;

float revelar(float y, float quanto)
{
    float limite = mix(0.15, 2.75, quanto);
    float corpo = 1.0 - smoothstep(limite - 0.02, limite, y);
    float frente = exp(-14.0 * max(0.0, limite - y)) * (1.0 - smoothstep(0.92, 1.0, quanto));
    return corpo * (1.0 + 5.0 * frente);
}

void MAIN()
{
    float linhas = 0.75 + 0.25 * sin(posicaoMundo.y * 130.0 - tempo * 3.0);
    FRAGCOLOR = vec4(cor * revelar(posicaoMundo.y, revelacao) * 0.6 * linhas, 0.0);
}
