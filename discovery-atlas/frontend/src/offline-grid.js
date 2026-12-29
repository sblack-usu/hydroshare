// Local graticule for private coordinates. No network or external tile layer.
export function offlineGrid(L, map) {
  const Grid=L.GridLayer.extend({
    createTile(c) {
      const canvas=document.createElement("canvas");
      canvas.width=canvas.height=256;
      const ctx=canvas.getContext("2d");
      ctx.fillStyle="#edf5f6";ctx.fillRect(0,0,256,256);
      ctx.strokeStyle="#c1d7dc";ctx.fillStyle="#406572";ctx.font="12px sans-serif";
      for(let i=0;i<256;i+=128){
        ctx.beginPath();ctx.moveTo(i,0);ctx.lineTo(i,256);ctx.moveTo(0,i);ctx.lineTo(256,i);ctx.stroke();
        for(let j=0;j<256;j+=128){
          const p=map.unproject([256*c.x+i,256*c.y+j],c.z);
          const digits=Math.max(1,Math.ceil(c.z/3));
          ctx.fillText(p.lat.toFixed(digits)+"°, "+p.lng.toFixed(digits)+"°",i+4,j+15);
        }
      }
      return canvas;
    }
  });
  new Grid({maxZoom:19,attribution:"Offline · latitude, longitude"}).addTo(map);
}
