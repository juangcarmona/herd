import {build} from 'esbuild';
import {readFile, writeFile} from 'node:fs/promises';
const result=await build({entryPoints:['ui/operator.js'],bundle:true,format:'esm',minify:true,metafile:true,outfile:'src/Herd.ControlPlane/wwwroot/console.js'});
const packages=[...new Set(Object.keys(result.metafile.inputs).map(p=>p.match(/(?:^|\/)(node_modules\/(?:@[^/]+\/[^/]+|[^/]+))/)?.[1]).filter(Boolean))].sort();
if (!packages.length) throw Error('The bundled editor must retain its dependency license notices.');
const notices=['Third-party components bundled in console.js. All rights and license notices follow.\n'];
for(const directory of packages){const pkg=JSON.parse(await readFile(directory+'/package.json','utf8'));let license;for(const name of ['LICENSE','LICENSE.md','LICENSE.txt']){try{license=await readFile(directory+'/'+name,'utf8');break;}catch{}}if(!license)throw Error('Missing license for '+pkg.name);notices.push(`${pkg.name} ${pkg.version}\n${license}`);}
await writeFile('src/Herd.ControlPlane/wwwroot/console-licenses.txt',notices.join('\n\n'));
console.log(`Built operator editor with ${packages.length} dependency license notices.`);
