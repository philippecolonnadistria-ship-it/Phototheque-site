// La Fifoutheque — source pixels, dimensions in cm.
export function printGate({pixelWidth,pixelHeight,widthCm,heightCm,masterVerified=false,minimumDpi=150}) {
 if (![pixelWidth,pixelHeight,widthCm,heightCm,minimumDpi].every(v=>Number.isFinite(v)&&v>0)) throw new RangeError("Dimensions invalides");
 const dpi=Math.min(pixelWidth*2.54/widthCm,pixelHeight*2.54/heightCm);
 return {dpi:Math.floor(dpi),eligible:masterVerified===true&&dpi>=minimumDpi};
}
// 150 dpi provisional demo threshold; crop, bleed and viewing distance need separate validation.
// Never use preview dimensions as verified master dimensions.
// Source checked 2026-12-18: https://api.artic.edu/docs/
