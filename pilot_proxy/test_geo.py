import tempfile
import subprocess
import os
from test_beta_login import running
from remote_store import RID, REV
from fake_remote import FakeRemote
from beta_page import LoginServer, Path, TITLE, json
from local_editor import Editor
from full_demo import BASE

from test_editor import Mock, seed_designated


def test_page():
    api = Mock()
    with tempfile.TemporaryDirectory() as tmp, running(LoginServer(api, 0)) as host:
        host.RequestHandlerClass = Editor
        from full_discovery import ResourceIndex

        host.atlas = ResourceIndex(os.environ["PILOT_ATLAS"]) if os.getenv("PILOT_ATLAS") else None
        host.overlay = Path(tmp)
        host.draft = {**BASE, "name": TITLE, "additionalProperty": [{"name": "Gauge", "value": "Logan"}]}
        host.designated = RID
        host.remote = FakeRemote()
        host.home = True
        seed_designated(host)
        subprocess.run(
            [
                "node",
                "-e",
                """
const {chromium}=require('playwright');
(async()=>{
const browser=await chromium.launch({executablePath:process.env.HEADLESS_CHROME});
try{
const page=await browser.newPage();
const url=process.argv[1];

await page.route('**/*',r=>{
const u=new URL(r.request().url());
if(u.origin===url)return r.continue();
if(u.origin==='http://127.0.0.1:18762')return r.fulfill({status:403});
return r.abort()});
page.on('response',r=>{if(r.status()>=400)console.log(r.status(),new URL(r.url()).pathname)});
page.on('pageerror',e=>console.log(e.message.slice(0,100)));
await page.goto(url+'/')
await page.getByText('Sign in with HydroShare').click()
await page.getByRole('heading',{name:'My Resources'}).waitFor()
await page.locator('a[href*="'+process.argv[2]+'"]').first().click();

const assert=require('node:assert/strict')
const root=url+'/pilot-owned/'+process.argv[2]+'/'
const key=root+'.hsmetadata/user_metadata.json'
page.setDefaultTimeout(12000)
await page.getByRole('button',{name:'Edit Metadata',exact:true}).first().click()
const input=page.locator('[id="#/properties/name-input"]')
await input.waitFor()
const before=await page.request.get(key)

page.setDefaultTimeout(4000)
const openMap=async()=>{
 await page.locator('#spatial').getByText('Edit',{exact:true}).click()
 await page.waitForTimeout(500)
}
await openMap()
const dialog=page.locator('.v-dialog.v-overlay--active')
await dialog.locator('input').first().fill('Cache Valley')
const map=dialog.locator('.map-layout .leaflet-container:visible')
await map.click({position:{x:135,y:110}})
await page.waitForTimeout(500)
await dialog.getByText('Done',{exact:true}).click()
await page.waitForTimeout(500)
const saveGeo=async()=>{
 page.once('dialog',d=>d.accept())
 const wait=page.waitForResponse(r=>r.request().method()==='PUT')
 await page.getByRole('button',{name:'Save',exact:true}).first().click()
 const res=await wait
 console.log(res.status(),JSON.stringify(res.request().postDataJSON().spatialCoverage))
 assert.equal(res.status(),200)
}
await saveGeo()
const urlView=url+'/resource-v2/'+process.argv[2]
await page.goto(urlView)
await page.locator('#spatial .leaflet-marker-icon').first().waitFor()
console.log('PASS point')
await page.getByRole('button',{name:'Edit Metadata',exact:true}).first().click()
await openMap()
await dialog.getByText('Bounding box',{exact:true}).click()
await page.waitForTimeout(500)

await dialog.locator('[title="Draw a bounding box"]').click()
await map.scrollIntoViewIfNeeded()
const rect=await map.boundingBox()
await page.mouse.move(rect.x+100,rect.y+95)
await page.mouse.down()
await page.mouse.move(rect.x+210,rect.y+170,{steps:10})
await page.mouse.up()
await page.waitForTimeout(450)
await dialog.getByText('Done',{exact:true}).click()
await page.waitForTimeout(500)
await saveGeo()
await page.goto(urlView)
await page.locator('#spatial .leaflet-overlay-pane path').first().waitFor({state:'attached'})
console.log('PASS rectangle')
}finally{await browser.close()}
})()
""",
                host.origin,
                RID,
            ],
            check=True,
        )
        assert len(list(Path(tmp).glob("*/*/provenance.json"))) == 3
        assert api.count == 0
        assert host.remote.data == {REV + "legacy.json": b"legacy untouched"} and host.remote.active == 0
        assert json.loads(
            (
                host.overlay / RID / (host.overlay / RID / "current").read_text() / "dataset_metadata.json"
            ).read_bytes()
        )["spatialCoverage"]["geo"]["box"]
        print("PASS pilot snapshot, beta metadata unchanged")


if __name__ == "__main__":
    test_page()
