VARYING vec3 posicaoMundo;
VARYING vec3 normalMundo;

void MAIN()
{
    posicaoMundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    normalMundo = normalize(NORMAL_MATRIX * NORMAL);
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
