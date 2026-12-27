VARYING vec2 coordenada;

void MAIN()
{
    coordenada = UV0;
    POSITION = MODELVIEWPROJECTION_MATRIX * vec4(VERTEX, 1.0);
}
