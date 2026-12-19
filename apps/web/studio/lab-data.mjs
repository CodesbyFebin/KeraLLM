// RFC 4180-style CSV parser. Everything remains in the caller's browser.
export function parseCSV(source) {
  const input=source.replace(/^\uFEFF/,'');
  const rows=[];let row=[],field='',quoted=false,closed=false;
  const value=()=>{row.push(field);field='';closed=false;};
  const line=()=>{value();rows.push(row);row=[];};
  for(let i=0;i<input.length;i++){
    const ch=input[i];
    if(quoted){
      if(ch==='"'){if(input[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}
      else field+=ch;
    }else if(ch===',')value();
    else if(ch==='\n'||ch==='\r'){if(ch==='\r'&&input[i+1]==='\n')i++;line();}
    else if(closed)throw Error('Unexpected text after quoted field');
    else if(ch==='"'){if(field)throw Error('Unexpected quote in unquoted field');quoted=true;}
    else field+=ch;
  }
  if(quoted)throw Error('Unclosed CSV quote');
  if(row.length||field||closed)line();
  if(!rows.length)throw Error('CSV is empty');
  const headings=rows.shift();
  if(headings.some(h=>!h.trim())||new Set(headings).size!==headings.length)throw Error('CSV headers must be unique and nonempty');
  return rows.map((r,i)=>{
    if(r.length!==headings.length)throw Error('CSV row '+(i+2)+' has the wrong column count');
    return Object.fromEntries(headings.map((h,j)=>[h,r[j]]));
  });
}
export function toJupyter(cells){
  return {nbformat:4,nbformat_minor:5,metadata:{kernelspec:{display_name:'Python 3',language:'python',name:'python3'},language_info:{name:'python'}},
    cells:cells.map((code,i)=>({id:'kerallm-'+(i+1),cell_type:'code',execution_count:null,metadata:{},outputs:[],source:code.split(/(?<=\n)/)}))};
}
export function fromJupyter(notebook){
  if(notebook?.nbformat!==4||!Array.isArray(notebook.cells))throw Error('Expected a Jupyter notebook (nbformat 4)');
  const code=notebook.cells.filter(c=>c.cell_type==='code').map(c=>Array.isArray(c.source)?c.source.join(''):c.source);
  if(code.length>50||code.some(c=>typeof c!=='string'||c.length>50000))throw Error('Limit: 50 code cells of 50,000 characters each');
  return code.length?code:[''];
}
