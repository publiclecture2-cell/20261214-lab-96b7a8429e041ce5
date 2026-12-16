const videoList = document.querySelector('.videos');
const clips = Array.from(videoList.children);

for (let index = clips.length - 1; index > 0; index -= 1) {
  const randomIndex = Math.floor(Math.random() * (index + 1));
  [clips[index], clips[randomIndex]] = [clips[randomIndex], clips[index]];
}

videoList.append(...clips);
