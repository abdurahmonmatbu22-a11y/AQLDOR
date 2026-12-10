/** Browser-side text extraction for the staff test composer. Files never leave the browser. */
function xmlEntities(value: string) {
  return value
    .replace(/&#x([0-9a-f]+);/gi, (_, code: string) => String.fromCodePoint(Number.parseInt(code, 16)))
    .replace(/&#(\d+);/g, (_, code: string) => String.fromCodePoint(Number.parseInt(code, 10)))
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&');
}

async function docxText(bytes: Uint8Array): Promise<string> {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let offset = 0;
  while (offset + 30 < bytes.length) {
    if (view.getUint32(offset, true) !== 0x04034b50) break;
    const method = view.getUint16(offset + 8, true);
    const compressedSize = view.getUint32(offset + 18, true);
    const nameLength = view.getUint16(offset + 26, true);
    const extraLength = view.getUint16(offset + 28, true);
    const name = new TextDecoder().decode(bytes.slice(offset + 30, offset + 30 + nameLength));
    const start = offset + 30 + nameLength + extraLength;
    const end = start + compressedSize;
    if (name === 'word/document.xml') {
      const compressed = bytes.slice(start, end);
      let xml: string;
      if (method === 0) xml = new TextDecoder().decode(compressed);
      else if (method === 8 && typeof DecompressionStream !== 'undefined') {
        const stream = new DecompressionStream('deflate-raw');
        const decoded = new Response(stream.readable).arrayBuffer();
        const writer = stream.writable.getWriter();
        await writer.write(compressed); await writer.close();
        xml = new TextDecoder().decode(await decoded);
      } else throw new Error('DOCX faylni ochib bo‘lmadi. Matnni nusxalab joylang.');
      return xmlEntities(xml.replace(/<w:tab\s*\/>/g, '\t').replace(/<w:br\s*\/>/g, '\n').replace(/<\/w:p>/g, '\n').replace(/<[^>]+>/g, ''));
    }
    if (!compressedSize) break;
    offset = end;
  }
  throw new Error('DOCX faylni o‘qib bo‘lmadi. Matnni nusxalab joylang.');
}

function pdfText(bytes: Uint8Array): string {
  const raw = new TextDecoder('latin1').decode(bytes);
  const chunks: string[] = [];
  const decodeLiteral = (literal: string) => literal.replace(/\\([0-7]{1,3})/g, (_, octal: string) => String.fromCharCode(Number.parseInt(octal, 8))).replace(/\\([nrtbf()\\])/g, (_, char: string) => ({ n: '\n', r: '\r', t: '\t', b: '\b', f: '\f' }[char] || char));
  const stringPattern = /\(((?:\\.|[^\\()])*)\)/g;
  for (const match of raw.matchAll(/\[((?:.|\n)*?)\]\s*TJ|\(((?:\\.|[^\\()])*)\)\s*Tj/g)) {
    if (match[1] !== undefined) {
      const parts = [...match[1].matchAll(stringPattern)].map((item) => decodeLiteral(item[1]));
      chunks.push(parts.join(''));
    } else chunks.push(decodeLiteral(match[2]));
  }
  const text = chunks.join('\n').trim();
  if (text.length < 15) throw new Error('Bu PDF’dan matn o‘qilmadi. Skannerlangan PDF bo‘lsa matnni nusxalab joylang.');
  return text;
}

export async function extractTestFileText(file: File): Promise<string> {
  if (file.size > 20 * 1024 * 1024) throw new Error('Fayl hajmi 20 MB dan oshmasligi kerak.');
  const name = file.name.toLowerCase();
  if (/\.(txt|md)$/i.test(name)) return file.text();
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (name.endsWith('.docx')) return docxText(bytes);
  if (name.endsWith('.pdf')) return pdfText(bytes);
  throw new Error('TXT, MD, DOCX, PDF yoki JSON fayl tanlang.');
}
