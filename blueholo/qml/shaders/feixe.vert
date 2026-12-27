VARYING float altura;
VARYING vec3 posicaoMundo;
VARYING vec3 normalMundo;

void MAIN()
{
    altura = VERTEX.y / 100.0 + 0.5;
    posicaoMundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    normalMundo = normalize(NORMAL_MATRIX * NORMAL);
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
