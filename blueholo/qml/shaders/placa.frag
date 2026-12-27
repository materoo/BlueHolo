VARYING vec2 coordenada;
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
    vec4 imagem = texture(textura, coordenada);
    vec2 passo = vec2(0.006);
    float vizinhos = texture(textura, coordenada + vec2(passo.x, 0.0)).a
                   + texture(textura, coordenada - vec2(passo.x, 0.0)).a
                   + texture(textura, coordenada + vec2(0.0, passo.y)).a
                   + texture(textura, coordenada - vec2(0.0, passo.y)).a;
    float contorno = clamp(abs(imagem.a * 4.0 - vizinhos), 0.0, 1.0);
    vec2 margem = min(coordenada, 1.0 - coordenada);
    float moldura = 1.0 - smoothstep(0.0, 0.008, min(margem.x, margem.y));
    float luz = dot(imagem.rgb, vec3(0.299, 0.587, 0.114));
    float linhas = 0.75 + 0.25 * sin(coordenada.y * 330.0 - tempo * 3.0);
    float brilho = (imagem.a * (0.15 + 0.8 * luz) + contorno * 0.7 + moldura * imagem.a * 0.6) * linhas;
    FRAGCOLOR = vec4(cor * revelar(posicaoMundo.y, revelacao) * brilho, 0.0);
}
