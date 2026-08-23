const fs = require('fs');
const { Contract } = require('sevm');
require('sevm/4byte'); // enable 4byte name resolution if available
const binfile = process.argv[2];
const outfile = process.argv[3];
let code = fs.readFileSync(binfile,'utf8').trim();
if (code.startsWith('0x')) code = code.slice(2);
try {
  const c = new Contract(code);
  let sol;
  try { sol = c.solidify(); } catch(e){ sol = c.decompile ? c.decompile() : String(e); }
  fs.writeFileSync(outfile, sol);
  console.log("decompiled ->", outfile, "chars", sol.length);
  // also dump function list
  const fns = Object.keys(c.functions||{});
  console.log("functions:", fns.length);
} catch(e){
  console.log("ERR", e.message);
}
