import assert from 'node:assert/strict';
import { browse } from './browse.mjs';
const valid={id:'met-123',titleFr:'Épreuve',titleOriginal:'Test',artist:'Artiste',rights:'CC0 (Met Open Access)',rightsSource:'https://www.metmuseum.org/policies/terms-and-conditions',checkedAt:'2026-12-17',source:'https://www.metmuseum.org/art/collection/search/123',image:'https://images.metmuseum.org/test.jpg',thumbnail:'https://images.metmuseum.org/thumb.jpg'};
const baseline=browse([valid]);
assert.notDeepEqual(baseline,browse([]),'Une référence conforme doit apparaître');
for(const patch of [{rights:'Tous droits réservés'},{rightsSource:'https://example.org'},{titleOriginal:''},{image:'http://example.org/a.jpg'},{id:'unknown'},{checkedAt:''}]){
 assert.deepEqual(browse([{...valid,...patch}]),browse([]),JSON.stringify(patch));
}
console.log('7 assertions catalogue réussies (données fictives uniquement)');
