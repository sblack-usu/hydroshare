import {chromium} from "playwright-core"
import assert from "node:assert/strict"
const [rid,action]=process.argv.slice(2)
const origin="http://127.0.0.1:"+(process.env.REPO_PORT||19190)
const browser=await chromium.launch({executablePath:process.env.HEADLESS_CHROME})
const p=await browser.newPage({httpCredentials:{username:"asdf",password:"asdf",origin}})
p.setDefaultTimeout(18000)
const errors=[]
p.on('pageerror',e=>{console.log(e.message);errors.push(e.message)})
p.on('response',r=>{if(r.status()>=400)console.log(r.status(),r.url())})
const click=name=>p.getByRole("button",{name,exact:true}).first().click()
try{
 await p.goto(origin+"/api/session?require=true")
 await p.goto(origin+"/resource-v2/"+rid)
 await p.locator(".file-detail summary").first().click()
 await click("Edit GeoTIFF metadata")
 const field=p.locator('.raster-form [id="#/properties/bandName-input"]')
 await field.waitFor()
 if(action==="reset"){
   assert.equal(await field.inputValue(),"Snow depth")
   await click("Reset overrides")
 }else{
   await field.fill("Snow depth")
 }
 await p.screenshot({path:"/tmp/hsacl-rasterform.png"})
 await click("Save file metadata")
 await p.getByText("File metadata updated.",{exact:true}).first().waitFor()
 await p.locator(".file-detail td").getByText(action==="reset"?"Band 1":"Snow depth",{exact:true}).first().waitFor({timeout:1500}).catch(async()=>await p.locator(".file-detail td").filter({hasText:action==="reset"?"Band 1":"Snow depth"}).first().waitFor())
 assert.deepEqual(errors,[])
 console.log("PASS browser GeoTIFF",action)
}finally{await p.screenshot({path:"/tmp/hsacl-raster.png"});await browser.close()}
