VARYING vec2 coordenada;

float aro(float distancia, float raio, float largura)
{
    return 1.0 - smoothstep(largura * 0.5, largura * 0.5 + 0.006, abs(distancia - raio));
}

void MAIN()
{
    vec2 p = coordenada * 2.0 - 1.0;
    float distancia = length(p);
    float angulo = fract(atan(p.x, p.y) / 6.2831853 + 1.0);
    float preenchido = angulo <= carga ? 1.0 : 0.0;
    float anel = aro(distancia, 0.86, 0.07) * mix(0.12, 1.0, preenchido);
    float marcas = aro(distancia, 0.965, 0.025) * step(0.82, fract(angulo * 60.0)) * 0.5;
    float giro = step(0.5, fract(angulo * 6.0 + tempo * 0.03));
    float interno = aro(distancia, 0.6, 0.012) * (0.25 + 0.5 * giro) + aro(distancia, 0.5, 0.006) * 0.4;
    float halo = exp(-4.5 * distancia * distancia) * 0.45;
    float atraso = fract(angulo - tempo * 0.22);
    float rastro = pow(atraso, 5.0) * (1.0 - smoothstep(0.84, 0.86, distancia)) * 0.55;
    float circulos = aro(distancia, 0.24, 0.006) + aro(distancia, 0.42, 0.006) + aro(distancia, 0.78, 0.006);
    float radar = rastro + circulos * 0.35 + aro(distancia, 0.86, 0.012) * 0.8;
    vec3 luz = corAnel * anel * (1.0 - varredura)
             + cor * (marcas + interno + halo * (1.0 - 0.7 * varredura) + radar * varredura);
    FRAGCOLOR = vec4(luz * intensidade, 0.0);
}
