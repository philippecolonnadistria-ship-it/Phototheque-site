// La Fifoutheque — panier de démonstration, sans paiement.
export function makeCart(price, rates, isVerified) {
 const lines = new Map();
 const snapshot = () => Array.from(lines.values(), x => ({...x}));
 return {
  add(id, options) {
   if(typeof id !== 'string' || !id || !isVerified(id)) throw new Error('Œuvre non vérifiée');
   const q = price(options, rates);
   const key = JSON.stringify([id,q.width,q.height,q.support,q.finish]);
   const quantity = q.quantity + (lines.get(key)?.quantity || 0);
   const updated = price({...q,quantity},rates);
   lines.set(key,{...updated,id,key});
   return snapshot();
  },
  remove(key) { lines.delete(key); return snapshot(); },
  clear() { lines.clear(); },
  snapshot,
  total() { return snapshot().reduce((sum,x)=>sum+x.totalCents,0); },
  preview() {
   if(!lines.size) throw new Error('Panier vide');
   return {demo:true, payment:false, lines:snapshot(), totalCents:this.total()};
  }
 };
}
