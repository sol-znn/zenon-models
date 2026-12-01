import * as THREE from 'three'
import { tag } from './kit'

export const AURORA = {
  green: new THREE.Color('#3bda57'),
  blue: new THREE.Color('#446aef'),
  pink: new THREE.Color('#f91690'),
}

export function auroraMaterial(axis: 'x' | 'y' = 'y', span = 1, gain = 1.4, opacity = 1) {
  return tag(
    new THREE.ShaderMaterial({
      uniforms: {
        a: { value: AURORA.green },
        b: { value: AURORA.blue },
        c: { value: AURORA.pink },
        span: { value: span },
        gain: { value: gain },
        op: { value: opacity },
      },
      vertexShader: `varying float u; void main(){ vec4 w = modelMatrix*vec4(position,1.); u = (w.${axis} + w.z*0.5); gl_Position = projectionMatrix*viewMatrix*w; }`,
      fragmentShader: `uniform vec3 a; uniform vec3 b; uniform vec3 c; uniform float span; uniform float gain; uniform float op; varying float u;
        void main(){ float k = fract(u/span); vec3 col = k < .5 ? mix(a,b,k*2.) : mix(b,c,(k-.5)*2.);
          gl_FragColor = vec4(col*gain, op); }`,
      transparent: opacity < 1,
      toneMapped: false,
    }),
  )
}
