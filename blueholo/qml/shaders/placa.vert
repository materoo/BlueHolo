VARYING vec2 coordenada;
VARYING vec3 posicaoMundo;

void MAIN()
{
    coordenada = UV0;
    posicaoMundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
