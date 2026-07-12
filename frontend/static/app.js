async function submitJob() {
  const mode = document.getElementById('mode').value;
  const account = document.getElementById('account').value;
  const scene = document.getElementById('scene').value;
  const panel = document.getElementById('panel').value;
  const output = document.getElementById('output').value;
  const result = document.getElementById('result');
  const preview = document.getElementById('preview');

  const payload = { account, scene, panel, output };
  const url = mode === 'image' ? '/image/generate' : '/video/generate';

  result.textContent = 'Running...';
  preview.innerHTML = '';
  preview.style.display = 'none';
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await response.json();
    result.textContent = JSON.stringify(data, null, 2);
    if (mode === 'image' && data.output) {
      const imageUrl = '/preview/' + data.output.replace(/\\/g, '/').replace(/^[A-Za-z]:\//, '');
      preview.innerHTML = `<img src="${imageUrl}" alt="Generated preview">`;
      preview.style.display = 'block';
    }
  } catch (err) {
    result.textContent = 'Error: ' + err;
  }
}
