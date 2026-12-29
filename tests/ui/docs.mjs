import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const base="http://127.0.0.1:"+(process.env.REPO_PORT||19190)
const browser=await chromium.launch({executablePath:process.env.HEADLESS_CHROME})
const p=await browser.newPage({viewport:{width:1366,height:960}})
try{
 const spec=await (await p.request.get(base+"/openapi.json")).json()
 const paths=Object.keys(spec.paths)
 const overrides=spec.paths["/api/resources/{pk}/file-metadata-overrides/{name}"]
 assert.ok(overrides.get.responses["204"] && overrides.put)
 assert.match(overrides.get.description,/hasPart/)
 const ops=Object.values(spec.paths).flatMap(v=>Object.values(v))
 assert.equal(paths.length,21)
 assert.equal(ops.length,31)
 assert.ok(paths.every(path=>path.startsWith('/api/')))
 for(const o of ops){
  assert.ok(o.description&&o.summary&&o.tags.length===1)
  for(const param of o.parameters||[])assert.ok(param.description)
 }
 const errors=[]
 p.on("pageerror",e=>errors.push(e.message))
 await p.goto(base+"/docs")
 await p.locator(".opblock-tag").first().waitFor({timeout:10000})
 const tags=await p.locator(".opblock-tag").allTextContents()
 assert.equal(tags.length,8)
 for(const tag of spec.tags)assert.ok(tags.some(s=>s.includes(tag.name)),tag.name)
 assert.equal(await p.locator(".opblock").count(),ops.length)
 await p.locator(".opblock").filter({hasText:"Replace authored resource fields"}).locator(".opblock-summary").click()
 await p.getByText(/Obtain If-Match/).first().waitFor()
 await p.screenshot({path:"/tmp/hsacl-swagger.png"})
 assert.deepEqual(errors,[])
 console.log("PASS",base,paths.length,ops.length,tags.join(" / "))
}finally{await browser.close()}
