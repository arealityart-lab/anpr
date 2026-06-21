// ROI polygon drawing on a camera frame (UI-06).
// Loads the camera's current frame as the canvas background, lets the operator
// click to place polygon points, and POSTs them to /ui/roi/{camera}. The saved
// (x, y) list is exactly what capture.crop() consumes.
(function () {
  var camera = window.ANPR_CAMERA;
  var canvas = document.getElementById("roi");
  var ctx = canvas.getContext("2d");
  var points = (window.ANPR_ROI || []).map(function (p) { return [p[0], p[1]]; });
  var bg = new Image();
  bg.onload = redraw;
  bg.onerror = function () { setStatus("no frame available yet"); redraw(); };
  bg.src = "/ui/frame/" + encodeURIComponent(camera);

  function setStatus(s) { document.getElementById("status").textContent = s; }

  function redraw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (bg.complete && bg.naturalWidth) ctx.drawImage(bg, 0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = "#0f0"; ctx.fillStyle = "rgba(0,255,0,0.2)";
    if (points.length) {
      ctx.beginPath();
      ctx.moveTo(points[0][0], points[0][1]);
      points.forEach(function (p) { ctx.lineTo(p[0], p[1]); });
      if (points.length >= 3) ctx.closePath();
      ctx.stroke(); if (points.length >= 3) ctx.fill();
      points.forEach(function (p) { ctx.fillRect(p[0] - 2, p[1] - 2, 4, 4); });
    }
  }

  canvas.addEventListener("click", function (e) {
    var r = canvas.getBoundingClientRect();
    var sx = canvas.width / r.width, sy = canvas.height / r.height;
    points.push([Math.round((e.clientX - r.left) * sx), Math.round((e.clientY - r.top) * sy)]);
    redraw();
  });
  document.getElementById("clear").onclick = function () { points = []; redraw(); };
  document.getElementById("undo").onclick = function () { points.pop(); redraw(); };
  document.getElementById("save").onclick = function () {
    fetch("/ui/roi/" + encodeURIComponent(camera), {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ points: points })
    }).then(function (resp) {
      setStatus(resp.ok ? "saved " + points.length + " points" : "save failed (need >=3 in-bounds points)");
    });
  };
})();
