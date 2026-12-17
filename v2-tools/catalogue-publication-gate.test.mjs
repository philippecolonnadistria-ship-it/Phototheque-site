import {test} from 'node:test';
import assert from 'node:assert/strict';
import {publicationErrors,validateCatalogue} from './catalogue-publication-gate.mjs';
// Synthetic fixture only: never import into the actual catalogue.
const fixture={id:'fixture',titleFr:'Test',titleOriginal:'Test',institution:'Test',sourceUrl:'https://example.invalid/object',rightsUrl:'https://example.invalid/rights',imageUrl:'https://example.invalid/image',previewUrl:'https://example.invalid/preview',credit:'Test',verifiedAt:'2026-12-17',commercialRightsVerified:true,imageVerified:true,pixelWidth:3000,pixelHeight:4000};
test('complete synthetic record',()=>assert.deepEqual(publicationErrors(fixture),[]));
test('reject missing rights and image verification',()=>assert.ok(publicationErrors({...fixture,commercialRightsVerified:false,imageVerified:false}).includes('verification')));
test('reject insecure URL',()=>assert.ok(publicationErrors({...fixture,imageUrl:'http://example.invalid'}).includes('imageUrl')));
test('reject invalid dimensions',()=>assert.ok(publicationErrors({...fixture,pixelWidth:0}).includes('print dimensions')));
test('require geographic evidence',()=>assert.ok(publicationErrors({...fixture,region:'Corse'}).includes('geographic evidence')));
test('require original cinema format',()=>assert.ok(publicationErrors({...fixture,category:'cinema'}).includes('original poster format')));
test('reject duplicate',()=>assert.equal(validateCatalogue([fixture,fixture],2).ready,false));
test('enforce initial minimum',()=>{assert.equal(validateCatalogue([fixture]).ready,false);assert.equal(validateCatalogue(Array.from({length:100},(_,i)=>({...fixture,id:String(i)}))).ready,true);});
