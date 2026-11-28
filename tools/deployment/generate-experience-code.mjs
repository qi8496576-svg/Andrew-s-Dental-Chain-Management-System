import fs from 'node:fs/promises'
import path from 'node:path'

// Owner-controlled credentials stay outside the repository. Tokens are held only in memory.
const root=path.resolve(import.meta.dirname,'../..')
const config=JSON.parse(await fs.readFile(path.join(root,'ops/config/tencent-environment.json'),'utf8'))
const appid=(await fs.readFile(config.wechat_appid_file,'utf8')).trim()
const secret=(await fs.readFile(config.wechat_appsecret_file,'utf8')).trim()
const post=(url,body)=>fetch(url,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body),signal:AbortSignal.timeout(30000)})
// force_refresh=false avoids deliberately invalidating existing stable tokens.
const tokenResponse=await post('https://api.weixin.qq.com/cgi-bin/stable_token',{grant_type:'client_credential',appid,secret,force_refresh:false})
const token=await tokenResponse.json()
if(!token.access_token){console.log(JSON.stringify({stage:'stable_token',status:'BLOCKED',errcode:token.errcode}));process.exitCode=1}
else{
 const response=await post('https://api.weixin.qq.com/wxa/getwxacodeunlimit?access_token='+encodeURIComponent(token.access_token),{scene:'patient',page:'pages/index/index',check_path:false,env_version:'trial',width:860,auto_color:false,line_color:{r:23,g:119,b:139},is_hyaline:false})
 const bytes=Buffer.from(await response.arrayBuffer())
 const isPng=bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))
 const isJpg=bytes[0]===255&&bytes[1]===216
 if(!response.ok||(!isPng&&!isJpg)){let error={};try{error=JSON.parse(bytes.toString('utf8'))}catch{};console.log(JSON.stringify({stage:'getUnlimitedQRCode',status:'BLOCKED',errcode:error.errcode,http_status:response.status}));process.exitCode=1}
 else{
  const file='docs/access/patient-experience-code.'+(isPng?'png':'jpg')
  await fs.writeFile(path.join(root,file),bytes)
  const report={generated_at:new Date().toISOString(),api:'getUnlimitedQRCode',env_version:'trial',page:'pages/index/index',check_path:false,official_documentation:'https://developers.weixin.qq.com/miniprogram/dev/server/API/qrcode-link/qr-code/api_getunlimitedqrcode.html',official_code_lifetime:'permanent',file,bytes:bytes.length,phone_scan_verified:false,credentials_included:false}
  await fs.writeFile(path.join(root,'docs/verification/wechat-stable-experience-code.json'),JSON.stringify(report,null,2)+'\n')
  console.log(JSON.stringify(report))
 }
}
