// Uso: NODE_PATH=$(npm root -g) node card.js datos.json salida.png
const fs=require('fs');const {chromium}=require('playwright');
const d=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const f=n=>n.toLocaleString('es-AR',{maximumFractionDigits:1});
const rows=d.meals.map(m=>`<tr><td>${m[0]}</td><td class=r>${f(m[1])} kcal</td></tr>`).join('');
const html=`<html><body style="margin:0;background:#000;font-family:-apple-system,Helvetica,Arial,sans-serif">
<div id=c style="width:400px;padding:22px 20px;background:#000;color:#fff">
<div style="font-size:21px;font-weight:700;margin:0 0 18px">Acumulado del día</div>
<div style="background:#1f1f1f;border:1px solid #333;border-radius:20px;padding:22px 18px">
<div style="color:#aaa;font-size:15px">Ingesta calórica</div>
<div style="font-size:36px;font-weight:700;margin:14px 0 22px">${f(d.kcal)} kcal</div>
<div style="border-top:1px solid #3a3a3a;padding:20px 0;display:flex">
${[['Proteínas',d.p,'#4caf63'],['Carbohidratos',d.c,'#d9893b'],['Grasas',d.g,'#3d6ef0']].map(x=>`<div style="flex:1"><div style="color:#aaa;font-size:14px">${x[0]}</div><div style="color:${x[2]};font-size:25px;font-weight:600;margin-top:12px">${f(x[1])} g</div></div>`).join('')}
</div>
<table style="width:100%;border-collapse:collapse;border-top:1px solid #3a3a3a;font-size:16px;color:#fff">
<tr><th style="text-align:left;padding:22px 0 12px">Comida</th><th class=r style="padding:22px 0 12px">Calorías</th></tr>${rows}</table>
<div style="color:#aaa;font-size:14px;margin-top:14px">Valores nutricionales estimados.</div>
</div></div>
<style>td{padding:12px 0;border-top:1px solid #3a3a3a}.r{text-align:right}</style></body></html>`;
(async()=>{const b=await chromium.launch();const p=await b.newPage({deviceScaleFactor:2});await p.setContent(html);
await (await p.$('#c')).screenshot({path:process.argv[3]});await b.close();})();
