let coins = localStorage.getItem("coins")
  ? parseInt(localStorage.getItem("coins"))
  : 0;

function updateUI() {
  document.getElementById("coinCount").innerText = coins;
}

function addCoins(amount) {
  coins += amount;
  localStorage.setItem("coins", coins);
  updateUI();
  animateCoin();
}

function animateCoin() {
  let anim = document.getElementById("coinAnim");
  anim.style.display = "block";
  setTimeout(() => anim.style.display = "none", 1000);
}

function goEarn() {
  window.location.href = "earn.html";
}

function goHome() {
  window.location.href = "index.html";
}

function goPremium() {
  window.location.href = "premium.html";
}

function checkPremium() {
  updateUI();
  if (coins >= 100) {
    document.getElementById("locked").style.display = "none";
    document.getElementById("premium").style.display = "block";
  }
}

updateUI();
