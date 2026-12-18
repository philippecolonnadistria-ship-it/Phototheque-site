import assert from 'node:assert/strict';
import {printGate} from './master-print-gate-20261218.mjs';
const base={pixelWidth:3000,pixelHeight:4500,widthCm:40,heightCm:60,masterVerified:true};
assert.equal(printGate(base).eligible,true);
assert.equal(printGate({...base,masterVerified:false}).eligible,false);
assert.equal(printGate({...base,widthCm:100}).eligible,false);
assert.equal(printGate({pixelWidth:1500,pixelHeight:1500,widthCm:25.4,heightCm:25.4,masterVerified:true}).eligible,true);
assert.throws(()=>printGate({...base,widthCm:0}),RangeError);
console.log('5 checks passed');
