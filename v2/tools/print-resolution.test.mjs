import test from 'node:test';
import assert from 'node:assert/strict';
import {printResolution} from './print-resolution.mjs';
test('La Fifoutheque — dimensions et seuil de tirage',()=>{
 const base={pixelWidth:3000,pixelHeight:4500,widthCm:50,heightCm:75};
 assert.equal(printResolution(base).eligible,true);
 assert.equal(printResolution(base).dpi,152);
 assert.equal(printResolution({...base,widthCm:60}).eligible,false);
 assert.equal(printResolution({...base,minimumDpi:300}).eligible,false);
 assert.equal(printResolution({...base,pixelWidth:843}).eligible,false);
 assert.equal(printResolution({...base,pixelWidth:NaN}).eligible,false);
 assert.equal(printResolution({...base,pixelHeight:1.5}).eligible,false);
 assert.equal(printResolution({...base,widthCm:0}).eligible,false);
 assert.equal(printResolution(base).maxWidthCm,50.8);
});
