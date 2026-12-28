import tempfile
import subprocess
from test_beta_login import running, RID
from beta_page import INFO, LoginServer, Page, Path, time, provision


class Mock:
    scope = "read write"
    base = "http://127.0.0.1:1"
    count = 0

    def call(self, path, *a, **kw):
        if path == INFO:
            return {"username": "sblack"}
        if path == "/hsapi/resource/":
            self.count += 1
            return {"resource_id": RID}
        if "permission" in path:
            return {"permission": "owner"}
        if "sharing_status" in path:
            return {"sharing_status": "private"}
        if path == "/hsapi/resource/s3/" + RID + "/":
            return {"prefix": RID + "/data/contents/", "bucket": "fixture", "zone": "local"}
        raise AssertionError


def test_page():
    api = Mock()
    with tempfile.TemporaryDirectory() as tmp, running(LoginServer(api, 0)) as host:
        host.RequestHandlerClass = Page
        host.marker = Path(tmp) / "rid"
        host.sessions["mock"] = ("test", time.time() + 90)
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
await page.context().addCookies([{name:'pilot_session',value:'mock',url}]);
await page.route('**/*',r=>{
const u=new URL(r.request().url());
if(u.origin===url)return r.continue();
if(u.origin==='http://127.0.0.1:18762')return r.fulfill({status:403});
return r.abort()});
page.on('response',r=>{if(r.status()>=400)console.log(r.status(),new URL(r.url()).pathname)});
page.on('pageerror',e=>console.log(e.message.slice(0,100)));
await page.goto(url+'/auth/session');
await page.getByText(/Open or create/).click();
await page.waitForTimeout(3500);
console.log((await page.locator('body').innerText()).slice(0,420));
await page.locator('h1').filter({hasText:'Disposable HydroShare pilot'}).waitFor({timeout:2000});
}finally{await browser.close()}
})()
""",
                host.origin,
            ],
            check=True,
        )
        assert provision(api, "test", host.marker) == RID and api.count == 1


if __name__ == "__main__":
    test_page()
