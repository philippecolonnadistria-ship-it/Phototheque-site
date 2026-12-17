// La Fifoutheque — physical print limits, independent of preview images.
// Pass decoded production image dimensions, never thumbnail dimensions.
export function printResolution({pixelWidth,pixelHeight,widthCm,heightCm,minimumDpi=150}) {
  const values=[pixelWidth,pixelHeight,widthCm,heightCm,minimumDpi];
  if (!values.every(v=>typeof v==='number' && Number.isFinite(v) && v>0) ||
      !Number.isInteger(pixelWidth) || !Number.isInteger(pixelHeight)) {
    return {eligible:false,reason:'Dimensions ou résolution non vérifiées'};
  }
  // Conservative for a full-bleed crop, without artificial upsampling.
  const dpi=Math.min(pixelWidth*2.54/widthCm,pixelHeight*2.54/heightCm);
  return {eligible:dpi>=minimumDpi,dpi:Math.floor(dpi),minimumDpi,
    maxWidthCm:Math.floor(pixelWidth*2.54/minimumDpi*10)/10,
    maxHeightCm:Math.floor(pixelHeight*2.54/minimumDpi*10)/10};
}
