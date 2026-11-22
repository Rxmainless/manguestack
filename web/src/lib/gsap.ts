import { useGSAP } from '@gsap/react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(ScrollTrigger, useGSAP);

export const CURVA_ENTRADA = 'expo.out';

export { gsap, ScrollTrigger, useGSAP };
