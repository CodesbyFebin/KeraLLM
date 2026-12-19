// Analyser reads actual microphone samples locally; no playback or remote transport.
export function startMicWaveform(stream,canvas){
 const Audio=globalThis.AudioContext||globalThis.webkitAudioContext;
 if(!Audio)return ()=>{};
 let ctx,frame=0,stopped=false;
 try{
  ctx=new Audio();
  const analyser=ctx.createAnalyser();
  analyser.fftSize=1024;
  const source=ctx.createMediaStreamSource(stream);
  source.connect(analyser);
  const data=new Uint8Array(analyser.fftSize);
  const painter=canvas.getContext('2d');
  if(!painter)throw Error('Canvas unavailable');
  const draw=()=>{
   if(stopped)return;
   analyser.getByteTimeDomainData(data);
   const {width,height}=canvas;
   painter.clearRect(0,0,width,height);
   painter.strokeStyle='#b8e62e';painter.lineWidth=2;painter.beginPath();
   for(let i=0;i<data.length;i++){
    const x=width*i/(data.length-1),y=data[i]*height/255;
    if(i===0)painter.moveTo(x,y);else painter.lineTo(x,y);
   }
   painter.stroke();frame=requestAnimationFrame(draw);
  };
  const stop=()=>{if(stopped)return;stopped=true;cancelAnimationFrame(frame);canvas.hidden=true;source.disconnect();void ctx.close().catch(()=>{});};
  ctx.resume().then(()=>{if(!stopped&&ctx.state==='running'){canvas.hidden=false;draw();}}).catch(stop);
  return stop;
 }catch{
  canvas.hidden=true;
  if(ctx)void ctx.close().catch(()=>{});
  return ()=>{};
 }
}
