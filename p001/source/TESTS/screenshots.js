const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),d='file://'+process.argv[2],o=process.argv[3];
const p=await b.newPage({viewport:{width:1200,height:900},deviceScaleFactor:2});await p.goto(d+'/tool.html');await p.waitForTimeout(400);
console.log(await p.inputValue('#sCap'),'|',await p.textContent('#sOut'));await p.fill('#sCap','8');console.log('8|',await p.textContent('#sOut'));
await p.evaluate(()=>{document.activeElement.blur();scrollTo(0,0)});await p.screenshot({path:o+'/tool_top.png'});
await p.locator('#improve').scrollIntoViewIfNeeded();await p.evaluate(()=>document.querySelector('#improve').scrollIntoView());await p.screenshot({path:o+'/tool_improvement.png'});
await p.selectOption('#fCell','B');await p.locator('#pc').scrollIntoViewIfNeeded();await p.screenshot({path:o+'/tool_cell_B.png'});
await p.goto(d+'/index.html');await p.waitForTimeout(300);await p.screenshot({path:o+'/case_top.png'});
await p.goto(d+'/calculators.html');await p.waitForTimeout(300);await p.screenshot({path:o+'/calculators.png'});
const m=await b.newPage({viewport:{width:390,height:844},deviceScaleFactor:2});await m.goto(d+'/tool.html');await m.waitForTimeout(300);await m.screenshot({path:o+'/tool_phone.png'});await b.close()})()
