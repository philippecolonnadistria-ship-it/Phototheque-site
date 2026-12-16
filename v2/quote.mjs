// La Fifoutheque — calcul en centimes, dimensions en mm.
// Tarifs injectés, aucun tarif commercial présumé. Démo uniquement.
export function quote({width,height,quantity,support,finish},rates){
 if(![width,height,quantity].every(Number.isSafeInteger)||width<100||height<100||width>1600||height>1600||quantity<1||quantity>100)throw new RangeError("Dimensions ou quantité invalides");
 if(!Object.hasOwn(rates.supports,support)||!Object.hasOwn(rates.finishes,finish))throw new RangeError("Option inconnue");
 const s=rates.supports[support],f=rates.finishes[finish];
 if(!s.finishes.includes(finish))throw new RangeError("Finition incompatible");
 if(![s.centsPerM2,s.minimumCents,f.centsPerM2].every(n=>Number.isSafeInteger(n)&&n>=0&&n<=1000000))throw new RangeError("Tarif invalide");
 const area=width*height;
 const unitCents=Math.max(s.minimumCents,Math.ceil(area*(s.centsPerM2+f.centsPerM2)/1000000));
 return {unitCents,totalCents:unitCents*quantity,quantity,width,height,support,finish,demo:true};
}
