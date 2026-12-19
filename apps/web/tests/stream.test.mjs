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
