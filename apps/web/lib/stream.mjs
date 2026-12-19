// NDJSON response parser preserves Unicode across arbitrary network chunks.
export async function* events(stream) {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  try {
    while (true) {
      const {value, done} = await reader.read();
      pending += done ? decoder.decode() : decoder.decode(value, {stream: true});
      const lines = pending.split("\n");
      pending = lines.pop() ?? "";
      for (const line of lines) if (line.trim()) yield JSON.parse(line);
      if (done) break;
    }
    if (pending.trim()) yield JSON.parse(pending);
  } finally {
    await reader.cancel().catch(()=>{});
    reader.releaseLock();
  }
}

export function allowed(path, method) {
  if (method === "GET" && path === "cowork/connectors") return true;
  if (method === "POST" && /^cowork\/(custom|sarvam\/(chat|speech|transcribe|voice))$/.test(path)) return true;
  const uuid = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}";
  const doc = new RegExp("^cowork/sarvam/document/"+uuid+"$","i");
  if ((method === "GET" || method === "POST") && path === "cowork/sarvam/document") return true;
  if ((method === "GET" || method === "DELETE") && doc.test(path)) return true;
  if (method === "GET" && new RegExp("^cowork/sarvam/document/"+uuid+"/xlsx$","i").test(path)) return true;
  if (method === "POST" && new RegExp("^cowork/sarvam/document/"+uuid+"/pdf$","i").test(path)) return true;
  const labItem = new RegExp("^lab/(datasets|notebooks|competitions)/"+uuid+"$","i");
  const labList = /^lab\/(datasets|notebooks|competitions)$/;
  const communityList = /^lab\/community\/(discussions|models)$/;
  const communityItem = new RegExp("^lab/community/(discussions|models)/"+uuid+"$","i");
  if (method === "GET" && (communityList.test(path)||communityItem.test(path))) return true;
  if (method === "POST" && (communityList.test(path)||new RegExp("^lab/community/(discussions|models)/"+uuid+"/(vote|replies)$","i").test(path))) return true;
  if (method === "DELETE" && (communityItem.test(path)||new RegExp("^lab/community/(discussions|models)/"+uuid+"/replies/"+uuid+"$","i").test(path))) return true;
  if (method === "GET" && (labList.test(path)||labItem.test(path))) return true;
  if (method === "POST" && (labList.test(path)||new RegExp("^lab/notebooks/"+uuid+"$","i").test(path)||new RegExp("^lab/competitions/"+uuid+"/(submit|close)$","i").test(path))) return true;
  if (method === "DELETE" && labItem.test(path)) return true;
  if (method === "GET") return /^(sessions|capabilities)$/.test(path) ||
    new RegExp("^sessions/"+uuid+"$","i").test(path) ||
    new RegExp("^media/"+uuid+"(/content)?$","i").test(path);
  if (method === "DELETE") return new RegExp("^sessions/"+uuid+"$","i").test(path);
  return method === "POST" && /^(sessions|feedback|chat|image|video|speech|voice)$/.test(path);
}
