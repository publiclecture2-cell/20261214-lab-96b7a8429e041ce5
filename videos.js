function shuffleItems(selector) {
  const items = Array.from(document.querySelectorAll(selector));
  const parent = items[0]?.parentElement;
  if (!parent) return;

  for (let index = items.length - 1; index > 0; index -= 1) {
    const randomIndex = Math.floor(Math.random() * (index + 1));
    [items[index], items[randomIndex]] = [items[randomIndex], items[index]];
  }

  parent.append(...items);
}

shuffleItems('.videos > li');
shuffleItems('.endorsements > figure');
