import test from 'node:test'
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
const require=createRequire(import.meta.url)
const {bookingWindowEnd}=require('../../tmp/mini-http-test/pages/appointment-booking/booking-notice.js')
let definition,switched
globalThis.Page=value=>definition=value
globalThis.wx={switchTab:value=>{switched=value.url},navigateTo:value=>{switched=value.url}}
require('../../tmp/mini-http-test/pages/appointment-booking/index.js')
const noticeDefinition=definition
const page=()=>({...noticeDefinition,data:structuredClone(noticeDefinition.data),load(){},setData(values){Object.assign(this.data,values)}})

test('unauthenticated booking entry never displays the booking notice',()=>{
 const current=page();current.onShow();assert.equal(current.data.noticeOpen,false)
 current.showBookingNotice();assert.equal(current.data.noticeOpen,false)
 assert.equal(switched,'/pages/authentication/index?return_to=booking')
})
test('authenticated patient can acknowledge and reopen the booking notice',()=>{
 const current=page();current.data.authenticated=true;current.showBookingNotice();assert.equal(current.data.noticeOpen,true)
 current.acceptBookingNotice();assert.equal(current.data.noticeOpen,false)
 current.onShow();assert.equal(current.data.noticeOpen,false)
 current.showBookingNotice();assert.equal(current.data.noticeOpen,true)
})
test('declining notice returns to home without submitting a booking',()=>{
 const current=page();current.onShow();current.declineBookingNotice()
 assert.equal(switched,'/pages/index/index');assert.equal(current.data.noticeOpen,false)
})
test('seven-day booking window handles month, year and leap-day boundaries',()=>{
 assert.equal(bookingWindowEnd('2026-11-28'),'2026-12-04')
 assert.equal(bookingWindowEnd('2026-12-29'),'2027-01-04')
 assert.equal(bookingWindowEnd('2028-02-25'),'2028-03-02')
})
test('login from booking returns to booking only after successful authentication',async()=>{
 const {patientSession}=require('../../tmp/mini-http-test/services/session.js')
 const session=patientSession(),original=session.login
 session.login=async()=>({subject_id:'notice-unit',binding:null})
 try{
  require('../../tmp/mini-http-test/pages/authentication/index.js')
  const current={...definition,data:structuredClone(definition.data),setData(values){Object.assign(this.data,values)}}
  current.onLoad({return_to:'booking'});await current.login()
  assert.equal(current.data.authenticated,true)
  assert.equal(switched,'/pages/appointment-booking/index')
 }finally{session.login=original}
})

test('booking load rejects an unauthenticated session before opening notice',async()=>{
 const {patientSession}=require('../../tmp/mini-http-test/services/session.js')
 const {ApiFailure}=require('../../tmp/mini-http-test/services/http.js')
 const session=patientSession(),original=session.me
 session.me=async()=>{throw new ApiFailure(401,'AUTH_REQUIRED')}
 try{
  const current=page();current.load=noticeDefinition.load;current.data.noticeOpen=true;switched=undefined
  await current.load()
  assert.equal(current.data.authenticated,false);assert.equal(current.data.noticeOpen,false)
  assert.equal(switched,'/pages/authentication/index?return_to=booking')
 }finally{session.me=original}
})
