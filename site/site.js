const cards = [...document.querySelectorAll('.card')]
const topicLinks = document.querySelectorAll('.topics a, .hit')
const paper = document.getElementById('paper')
const redline = document.getElementById('redline')
const panel = document.getElementById('cards')
const isStacked = matchMedia('(max-width: 60rem)')

const showCard = id => {
  for (const card of cards) card.hidden = card.id !== id
  for (const link of topicLinks) {
    if (link.hash === `#${id}`) link.setAttribute('aria-current', 'true')
    else link.removeAttribute('aria-current')
  }
}

for (const link of topicLinks) {
  link.addEventListener('click', event => {
    event.preventDefault()
    showCard(link.hash.slice(1))
    if (isStacked.matches) panel.scrollIntoView()
  })
}

redline.addEventListener('click', () => {
  const isRedlined = paper.classList.toggle('redlined')
  redline.setAttribute('aria-pressed', String(isRedlined))
})

for (const button of document.querySelectorAll('.copy')) {
  button.addEventListener('click', async () => {
    const code = document.getElementById(button.dataset.copy)
    try {
      await navigator.clipboard.writeText(code.textContent)
      button.textContent = 'Copied'
    } catch {
      getSelection().selectAllChildren(code)
      button.textContent = 'Selected'
    }
    setTimeout(() => { button.textContent = 'Copy' }, 2000)
  })
  button.hidden = false
}

redline.hidden = false
const linked = cards.find(card => `#${card.id}` === location.hash)
showCard((linked ?? cards[0]).id)
