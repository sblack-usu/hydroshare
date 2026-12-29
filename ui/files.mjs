import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const base="http://127.0.0.1:"+(process.env.REPO_PORT||19190)
const browser=await chromium.launch({executablePath:process.env.HEADLESS_CHROME})
const p=await browser.newPage({httpCredentials:{username:"asdf",password:"asdf",send:"always"},viewport:{width:1350,height:946}})
p.setDefaultTimeout(11000)
const btn=name=>p.getByRole("button",{name,exact:true}).first()
const file=name=>p.locator(".file-detail summary").filter({hasText:name})
const tree=name=>p.locator("#fileExplorer .v-treeview").getByText(name,{exact:true}).first()
const errors=[]
p.on("pageerror",e=>{errors.push(e.message);console.log(e.message)})
p.on("response",r=>{if(r.status()>=400)console.log(r.status(),r.url())})
const shot=name=>p.screenshot({path:"/tmp/hsacl-"+name+".png"})
try{
 await p.goto(base+"/api/session?require=true")
 const id=(await (await p.request.post(base+"/api/resources",{data:{name:"Batch "+Date.now()}})).json()).id
 console.log("Resource",id)
 const root=base+"/api/resources/"+id+"/files/"
 await p.goto(base+"/resource-v2/"+id)
 await btn("Upload files").click()
 const names=["rivers.txt","peaks.txt"]
 await p.locator('.uppy-Dashboard input[type=file][multiple]').first().setInputFiles(names.map(name=>({name,mimeType:"text/plain",buffer:Buffer.from("bytes "+name)})))
 await p.locator(".uppy-StatusBar-actionBtn--upload").first().click()
 await p.locator(".uppy-StatusBar-actionBtn--done, .uppy-Dashboard-close").first().click()
 for(const name of names){
    await file(name).waitFor()
    assert.equal(await (await p.request.get(root+name)).text(),"bytes "+name)
 }
 await shot("browser")
 for(const [from,action,to] of [["rivers.txt","Copy","archive/river.txt"],["peaks.txt","Move or rename","hills.txt"]]){
   await tree(from).click()
   await btn(action).click()
   await p.getByLabel("Destination path").fill(to)
   await btn("Confirm").click()
   await file(to).waitFor()
   assert.equal(await (await p.request.get(root+to)).text(),"bytes "+from)
 }
 await p.locator("#fileExplorer .v-treeview .v-list-item").filter({hasText:"archive"}).first().locator(".v-list-item__prepend button").first().click()
 await tree("river.txt").waitFor()
 await shot("tree")
 assert.equal((await p.request.get(root+"peaks.txt")).status(),404)
 assert.deepEqual(errors,[])
 console.log("PASS multi-select, byte round trip, copy, rename and nested navigation")
}finally{await shot("fileslast");await browser.close()}
