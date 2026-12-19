import {test} from "node:test";
import assert from "node:assert/strict";
import {events,allowed} from "../lib/stream.mjs";
test("stream decodes split Malayalam bytes and lines",async()=>{
 const data=new TextEncoder().encode('{"text":"മലയാളം"}\n{"type":"done"}\n');
 const stream=new ReadableStream({start(c){for(const b of data)c.enqueue(Uint8Array.of(b));c.close();}});
 const result=[];for await(const e of events(stream))result.push(e);
 assert.deepEqual(result,[{text:"മലയാളം"},{type:"done"}]);
});
test("proxy only forwards approved method/path pairs",()=>{
 assert(allowed("chat","POST"));assert(!allowed("chat","GET"));assert(!allowed("../health","GET"));
 assert(allowed("media/6b8b8f0a-61fa-4e60-883f-8f85d7cdc730/content","GET"));
 assert(!allowed("media/foo/content","GET"));assert(!allowed("sessions","DELETE"));
});
test("KeraLab proxy routes are method-specific and UUID-bounded",()=>{
 const id="6b8b8f0a-61fa-4e60-883f-8f85d7cdc730";
 assert(allowed("lab/datasets","POST"));assert(allowed("lab/datasets/"+id,"GET"));
 assert(allowed("lab/notebooks/"+id,"POST"));assert(allowed("lab/competitions/"+id+"/submit","POST"));
 assert(allowed("lab/competitions/"+id+"/close","POST"));
 assert(!allowed("lab/competitions/"+id+"/submit","GET"));assert(!allowed("lab/datasets/"+id,"POST"));
 assert(!allowed("lab/notebooks/../sessions","GET"));assert(!allowed("lab/datasets","DELETE"));
});
test("community proxy routes reject arbitrary paths and wrong verbs",()=>{
 const id="6b8b8f0a-61fa-4e60-883f-8f85d7cdc730";
 assert(allowed("lab/community/discussions","GET"));assert(allowed("lab/community/models","POST"));
 assert(allowed("lab/community/discussions/"+id+"/vote","POST"));
 assert(allowed("lab/community/models/"+id+"/replies/"+id,"DELETE"));
 assert(!allowed("lab/community/models/"+id+"/vote","GET"));
 assert(!allowed("lab/community/admin","POST"));assert(!allowed("lab/community/discussions/../data","GET"));
});

test("Cowork proxy approves only fixed operation paths",()=>{
 assert(allowed("cowork/connectors","GET"));
 for(const path of ["custom","sarvam/chat","sarvam/speech","sarvam/transcribe","sarvam/voice"]){
  assert(allowed("cowork/"+path,"POST"));assert(!allowed("cowork/"+path,"GET"));
 }
 assert(!allowed("cowork/connectors","POST"));assert(!allowed("cowork/sarvam/../chat","POST"));
 assert(!allowed("cowork/sarvam/https://example.com","POST"));
});

test("Sarvam document operations are method and job UUID scoped",()=>{
 const root="cowork/sarvam/document",job=root+"/6b8b8f0a-61fa-4e60-883f-8f85d7cdc730";
 assert(allowed(root,"POST"));assert(allowed(root,"GET"));assert(!allowed(root,"DELETE"));
 assert(allowed(job,"GET"));assert(allowed(job,"DELETE"));assert(!allowed(job,"POST"));
 assert(allowed(job+"/xlsx","GET"));assert(!allowed(job+"/xlsx","POST"));
 assert(allowed(job+"/pdf","POST"));assert(!allowed(job+"/pdf","GET"));
 assert(!allowed(root+"/unknown","GET"));assert(!allowed(job+"/../results","GET"));
});
