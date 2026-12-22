// Generador para el prototipo visual de PG-08.
import {pathToFileURL} from 'node:url';
const {Workbook, SpreadsheetFile} = await import(new URL('../node_modules/@oai/artifact-tool/dist/artifact_tool.mjs',pathToFileURL(process.execPath)));
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';

let input = '';
process.stdin.setEncoding('utf8');
for await (const part of process.stdin) input += part;
const {cols, rows, sections, theme:t, group, negative, zebra, options: [bands, colors, totals]} = JSON.parse(input);
const book = Workbook.create();
const sheet = book.worksheets.add('Comisiones');
sheet.showGridLines = false;
const range = a => sheet.getRange(a);
const letter = n => String.fromCharCode(65+n);
const line = n => range('A'+n+':'+letter(cols.length-1)+n);
const money = k => ['sales','fee','bonus','adjustment','net'].includes(k);
const end = +bands + 1 + +totals + (sections.length
  ? sections.reduce((n,[,count,expanded])=>n+1+(expanded?count:0),0) : rows.length);
const area = range('A1:'+letter(cols.length-1)+end);
function paint(target, fill, color, bold=true) {
  target.format.fill = fill;
  target.format.font = {name:t.font_family.replace(/["']/g,''), size:parseFloat(t.font_size), bold, color};
}
paint(area, t.surface, t.text, false);
area.format.rowHeight = 23;
area.format.verticalAlignment = 'center';
let n = 1;
if (bands) {
  for (let i=0, b=0; i<cols.length; b++) {
    let j=i;
    while (cols[j+1]?.band.title===cols[i].band.title) j++;
    const title = range(letter(i)+'1:'+letter(j)+'1');
    if (j>i) title.merge();
    range(letter(i)+'1').values=[[cols[i].band.title]];
    paint(title,cols[i].band.fill,cols[i].band.text);
    title.format.horizontalAlignment='center';
    i=j+1;
  }
  n++;
}
line(n).values=[cols.map(c=>c.title)];
paint(line(n),t.header_bg,t.header_text);
sheet.freezePanes.freezeRows(n);
const start=++n;
cols.forEach(({width,key},i)=>{
  const col=letter(i);
  const cells=range(col+start+':'+col+end);
  cells.format.columnWidthPx=width;
  if (money(key)) cells.setNumberFormat('"$" #,##0;-"$" #,##0;"$" 0');
});
const labelCol = cols.findIndex(c=>!money(c.key));
const subtotals=[];
const checks=[];
function summary(label, data, expression, grand=false) {
  paint(line(n),grand?t.summary_bg:group.fill,grand?t.muted:group.text);
  if (labelCol>=0) {
    const cell=range(letter(labelCol)+n);
    cell.values=[[label]];

  }
  cols.forEach(({key},i)=>{
    if (!money(key)) return;
    const address=letter(i)+n;
    if (expression) range(address).formulas=[['=SUM('+expression(letter(i))+')']];
    else range(address).values=[[data.reduce((sum,row)=>sum+row[key],0)]];
    checks.push([address,data.reduce((sum,row)=>sum+row[key],0)]);
  });
  n++;
}
let offset=0;
for (const [region,count,expanded] of sections.length ? sections : [[null,rows.length,true]]) {
  const data=rows.slice(offset,offset+count);
  offset+=count;
  if (region!==null) {
    subtotals.push(n);
    const first=n+1;
    summary(region,data,expanded ? c=>c+first+':'+c+(first+count-1) : null);
    if (!expanded) continue;
  }
  const first=n;
  for (const row of data) {
    if (zebra && (n-start)%2) line(n).format.fill=t.zebra;
    line(n).values=[cols.map(c=>row[c.key])];
    n++;
  }
  const last=n-1;
  const pos=cols.findIndex(c=>c.key===negative.column);
  if (colors && negative.enabled && pos>=0) {
    const c=letter(pos);
    range(c+first+':'+c+last).conditionalFormats.add('cellIs',{
      operator:'lessThan',formula:negative.value,format:{fill:negative.fill,font:{color:negative.text,bold:negative.bold}}
    });
  }
}
if (totals) summary('Total general',rows,c=>sections.length ? subtotals.map(i=>c+i).join(',') : c+start+':'+c+(n-1),true);
for (let row=start-1; row<end; row++) {
  line(row).format.borders = {bottom:{style:'thin',color:t.border}};
}
book.recalculate();
const file=await SpreadsheetFile.exportXlsx(book);

const saved=await SpreadsheetFile.importXlsx(file);
const tab=saved.worksheets.getItem('Comisiones');
saved.recalculate();
for (const [addr, expected] of checks) assert.equal(tab.getRange(addr).values[0][0],expected,addr);
if (process.argv.includes('--review')) {
  const shot=await book.render({sheetName:'Comisiones',range:'A1:'+letter(cols.length-1)+end,scale:1,format:'png'});
  await fs.writeFile(new URL('./sheet.png',import.meta.url),new Uint8Array(await shot.arrayBuffer()));
  console.log((await saved.inspect({kind:'table',range:'Comisiones!A7:H9',include:'values,formulas',tableMaxRows:3,tableMaxCols:8})).ndjson);
  console.log((await saved.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!',options:{useRegex:true,maxResults:30}})).ndjson);
  tab.getRange('H3').values=[[252501]];
  saved.recalculate();
  assert.equal(tab.getRange('H9').values[0][0],checks.at(-1)[1]+1);
}
await fs.writeFile(process.argv[2], file.data);
console.log(checks.slice(-5));
