document.querySelectorAll('[data-review-carousel]').forEach(section => {
  const track = section.querySelector('.review-track');
  section.querySelector('.review-controls').hidden = false;
  section.querySelectorAll('[data-review-direction]').forEach(button => button.addEventListener('click', () => {
    track.scrollBy({left: Number(button.dataset.reviewDirection) * (track.querySelector('.review-quote').getBoundingClientRect().width + 20), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'});
  }));
});
