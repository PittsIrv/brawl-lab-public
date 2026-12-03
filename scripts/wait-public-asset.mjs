// Production aliases can briefly serve the previous HTML after Vercel reports READY.
// Retry only that propagation check; never accept a different asset as success.
export async function waitForPublicAsset(origin, asset, {request=fetch, attempts=12, pause=()=>new Promise(resolve=>setTimeout(resolve,5000))}={}) {
  let lastError;
  for(let attempt=0;attempt<attempts;attempt++) {
    try {
      const page=await request(origin,{cache:'no-store',signal:AbortSignal.timeout(10000)});
      if(page.status===200 && (await page.text()).includes(asset))return;
      lastError=new Error('Production must serve the newly built asset');
    } catch(error) {lastError=error;}
    if(attempt+1<attempts)await pause();
  }
  throw lastError;
}
