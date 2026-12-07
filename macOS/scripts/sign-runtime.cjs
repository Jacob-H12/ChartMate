'use strict';
const fs=require('node:fs');const path=require('node:path');const {execFileSync}=require('node:child_process');
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isSymbolicLink()?[]:e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
module.exports=async context=>{
  const root=path.join(context.appOutDir,'ChartMate.app/Contents/Resources/runtime');
  const release=process.env.CHARTMATE_RELEASE==='1';
  const identity=release?process.env.CSC_NAME:'-';
  if(!identity)throw Error('Set CSC_NAME for release signing.');
  for(const file of files(root)){
    const kind=execFileSync('/usr/bin/file',['-b',file],{encoding:'utf8'});
    if(!kind.includes('Mach-O'))continue;
    const args=['--force','--sign',identity];
    if(release)args.push('--options','runtime','--timestamp');
    // No JIT entitlements are necessary for these native inference tools.
    args.push(file);execFileSync('/usr/bin/codesign',args,{stdio:'inherit'});
  }
};
