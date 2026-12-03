import assert from 'node:assert/strict';
import {waitForPublicAsset} from './wait-public-asset.mjs';
let requests=0,pauses=0;
await waitForPublicAsset('https://example.test','/assets/current.js',{
  request:async()=>({status:200,text:async()=>++requests===1?'old page':'<script src="/assets/current.js"></script>'}),
  pause:async()=>{pauses++;}
});
assert.equal(requests,2);assert.equal(pauses,1);
requests=0;
await assert.rejects(waitForPublicAsset('https://example.test','/assets/current.js',{
  attempts:3,request:async()=>{requests++;return {status:200,text:async()=>'/assets/old.js'};},pause:async()=>{}
}),/newly built asset/);
assert.equal(requests,3);
await assert.rejects(waitForPublicAsset('https://example.test','/assets/current.js',{
  attempts:1,request:async()=>({status:500,text:async()=>'/assets/current.js'}),pause:async()=>{}
}),/newly built asset/);
console.log('PASS: production propagation retries remain bounded and require the exact asset.');
