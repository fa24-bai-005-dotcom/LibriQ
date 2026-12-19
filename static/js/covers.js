(() => {
  const PAL = [
    ["#365447", "#6F8870", "#F4EFE5"],
    ["#65483C", "#A8785C", "#F7EBDD"],
    ["#3D4B43", "#78866F", "#F2EBDD"],
    ["#6D4B43", "#A86F5D", "#F8EBDD"],
    ["#8A704D", "#B99A68", "#302B25"],
    ["#344B50", "#6D9290", "#F4EFE5"],
    ["#51483D", "#8D7861", "#F5EBDD"]
  ];
  const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]));
  function featuredCoverData(book, index = Math.max(0, (Number(book?.id) || 1) - 1)) {
    const [a,b,ink] = PAL[index % PAL.length];
    const title = String(book?.title || "LibriQ");
    const lines=[]; let line="";
    title.split(/\s+/).forEach(word=>{if((line+" "+word).trim().length>19&&line){lines.push(line);line=word;}else line=(line+" "+word).trim();}); if(line)lines.push(line);
    const titleSvg=lines.slice(0,5).map((x,i)=>`<text x="210" y="${300+i*35}" text-anchor="middle" font-family="Georgia,serif" font-size="${x.length>17?21:27}" fill="${ink}">${esc(x)}</text>`).join("");
    const motifs=[
      '<g fill="none" stroke="#f5e5d7" stroke-opacity=".58" stroke-width="2"><path d="M210 105c-42 24-55 58-35 85 18 23 50 8 35-13-13-18-33-5-23 8m23-80c42 24 55 58 35 85-18 23-50 8-35-13 13-18 33-5 23 8"/><path d="M210 90v130M140 155h140"/></g>',
      '<g fill="none" stroke="#f6e6d9" stroke-opacity=".55" stroke-width="2"><circle cx="210" cy="170" r="72"/><circle cx="210" cy="170" r="42"/><path d="M140 130l140 80M140 210l140-80M210 98v144"/></g>',
      '<g fill="none" stroke="#f6e2c8" stroke-opacity=".75" stroke-width="3"><path d="M55 240q75-105 155-25t155-5"/><circle cx="210" cy="170" r="24" fill="#f2d9b8" fill-opacity=".3"/><path d="M210 194v55"/></g>',
      '<g fill="none" stroke="#f7e5ce" stroke-opacity=".72"><path d="M45 200q80-95 165-25t165-35" stroke-width="3"/><circle cx="210" cy="170" r="90"/><circle cx="210" cy="170" r="65"/><circle cx="210" cy="170" r="35"/></g>',
      '<g fill="none" stroke="#7c4e43" stroke-opacity=".55" stroke-width="2"><circle cx="210" cy="165" r="76"/><path d="M210 78v174M123 165h174M150 105l120 120M270 105L150 225"/><circle cx="210" cy="165" r="18"/></g>',
      '<g fill="none" stroke="#f2ded0" stroke-opacity=".6" stroke-width="3"><path d="M115 210l35-40 30 20 42-78 45 64 35-22"/><path d="M105 235h210"/><text x="210" y="155" text-anchor="middle" font-size="54" fill="#f3e3d7">&lt;/&gt;</text></g>',
      '<g fill="none" stroke="#f5e4d4" stroke-opacity=".65" stroke-width="2"><circle cx="210" cy="165" r="70"/><path d="M140 165h140M210 95v140M160 115l100 100M260 115L160 215"/><circle cx="210" cy="165" r="12" fill="#f5e4d4"/></g>'
    ];
    const author=esc(String(book?.author||"LibriQ Collection").slice(0,35));
    const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="420" height="620" viewBox="0 0 420 620"><defs><linearGradient id="cover" x1="0" y1="0" x2="1" y2="1"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient><linearGradient id="shine"><stop stop-color="#fff" stop-opacity=".2"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".18"/></linearGradient></defs><rect width="420" height="620" fill="url(#cover)"/><rect x="15" y="15" width="390" height="590" fill="none" stroke="${ink}" stroke-opacity=".55"/><text x="210" y="55" text-anchor="middle" font-family="Arial" font-size="12" letter-spacing="4" fill="${ink}">LIBRIQ COLLECTION</text>${motifs[index%motifs.length]}${titleSvg}<path d="M82 500h256" stroke="${ink}" stroke-opacity=".5"/><text x="210" y="535" text-anchor="middle" font-family="Georgia" font-size="17" fill="${ink}">${author}</text><text x="210" y="574" text-anchor="middle" font-family="Arial" font-size="10" letter-spacing="3" fill="${ink}" opacity=".8">A WORLD OF KNOWLEDGE</text><rect width="420" height="620" fill="url(#shine)"/></svg>`;
    return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
  }
  window.LibriQCovers = { PAL, featuredCoverData };
})();
