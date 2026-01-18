let map;
let markers = [];

function initMap(){
  map = L.map('map').setView([35.6895, 139.6917], 13);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors'
  }).addTo(map);
}

function clearMarkers(){
  markers.forEach(m => map.removeLayer(m));
  markers = [];
}

async function loadReports(){
  const q = document.getElementById('q').value;
  const category = document.getElementById('category').value;
  const params = new URLSearchParams();
  if(q) params.set('q', q);
  if(category) params.set('category', category);
  const res = await fetch('/api/reports?' + params.toString());
  const data = await res.json();
  clearMarkers();
  data.forEach(r => {
    const m = L.marker([r.lat, r.lng]).addTo(map).bindPopup(`<b>${r.title}</b><br>${r.description}`);
    markers.push(m);
  });
}

async function pollNotifications(){
  const res = await fetch('/api/notifications');
  const list = await res.json();
  const ul = document.getElementById('notifications-list');
  ul.innerHTML = '';
  list.forEach(n => {
    const li = document.createElement('li');
    li.textContent = n.message;
    ul.appendChild(li);
  });
}

document.addEventListener('DOMContentLoaded', ()=>{
  if(document.getElementById('map')){
    initMap();
    loadReports();
    document.getElementById('search').addEventListener('click', loadReports);
    setInterval(pollNotifications, 5000);
  }
});
