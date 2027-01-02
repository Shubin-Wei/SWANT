// A click on a figure opens the file, where it can be enlarged.
document.addEventListener("click", (event) => {
  if (event.target.matches(".rst-content section > p > img")) window.open(event.target.src);
});
