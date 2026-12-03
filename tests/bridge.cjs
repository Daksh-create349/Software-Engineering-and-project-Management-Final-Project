
const {spawn} = require("node:child_process");
const {createInterface} = require("node:readline");
async function bridge(context, base) {
  const app = spawn(process.env.CERTISEVA_APP_PYTHON || "python", ["tests/asgi_bridge.py"], {stdio:["pipe","pipe","inherit"]});
  const requests = [];
  const lines = createInterface({input:app.stdout});
  lines.on("line",line=>requests.shift()?.(JSON.parse(line)));
  await context.route(base+"/**",async route=>{
    const r=route.request();
    const result = await new Promise(resolve=>{
      requests.push(resolve);
      app.stdin.write(JSON.stringify({method:r.method(),url:r.url(),headers:r.headers(),
        body:r.postDataBuffer()?.toString("base64")||""})+"\n");
    });
    await route.fulfill({...result,body:Buffer.from(result.body,"base64")});
  });
  context.on("close",()=>app.stdin.end());
  return app;
}
module.exports={bridge};

