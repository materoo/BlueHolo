VARYING float altura;
VARYING vec3 posicaoMundo;
VARYING vec3 normalMundo;

void MAIN()
{
    vec3 olhar = normalize(CAMERA_POSITION - posicaoMundo);
    float frente = abs(dot(normalize(normalMundo), olhar));
    float brilho = pow(1.0 - clamp(altura, 0.0, 1.0), 2.0) * frente * 0.16;
    FRAGCOLOR = vec4(cor * brilho * intensidade, 0.0);
}
