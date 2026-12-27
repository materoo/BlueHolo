VARYING vec3 posicaoMundo;

void MAIN()
{
    posicaoMundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
