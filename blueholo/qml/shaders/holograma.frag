VARYING vec3 posicaoMundo;
VARYING vec3 normalMundo;

float revelar(float y, float quanto)
{
    float limite = mix(0.15, 2.75, quanto);
    float corpo = 1.0 - smoothstep(limite - 0.02, limite, y);
    float frente = exp(-14.0 * max(0.0, limite - y)) * (1.0 - smoothstep(0.92, 1.0, quanto));
    return corpo * (1.0 + 5.0 * frente);
}

void MAIN()
{
    vec3 olhar = normalize(CAMERA_POSITION - posicaoMundo);
    float borda = pow(1.0 - abs(dot(normalize(normalMundo), olhar)), 2.2);
    float linhas = 0.72 + 0.28 * sin(posicaoMundo.y * 130.0 - tempo * 3.0);
    float varredura = exp(-90.0 * pow(fract(posicaoMundo.y * 0.35 - tempo * 0.12) - 0.5, 2.0));
    float brilho = (0.07 + 0.75 * borda + 0.1 * varredura) * linhas;
    FRAGCOLOR = vec4(cor * revelar(posicaoMundo.y, revelacao) * brilho, 0.0);
}
