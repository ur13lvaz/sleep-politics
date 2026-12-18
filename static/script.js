
// script.js 
// the document is now the entire page 
// We get elements by result in index.html and store them in a 
// variable called results 
const results = document.getElementById("results");

// When the user clicks the "go" button, we run this function
// It gets the ZIP code from the input field, calls the API, and displays the results 
// "asyng" means that the function will run in the background and not block the rest of the page from loading
document.getElementById("go").addEventListener("click", async () => {
    // We get the ZIP and show the loading message on the page
  const zip = document.getElementById("zip").value.trim();
  results.innerHTML = "<p>Loading...</p>";
   // Here we ask the python server for the data
  const response = await fetch(`/api/lookup?zip=${zip}`);
  const data = await response.json();
    // When the data errors it checks in python but we need a check here aswell 
    // app.py will return error when the zip is invalid or data is missing 
  if (data.error) {
    results.innerHTML = `<p>${data.error}</p>`;
    return;
  }

   // ---- Text for the third box changes with the score ----
  const impacts = {
    Higher: "Residents here tend to face fewer of the commute, schedule, and money pressures that are associated with short sleep. People here may have more room to protect their sleep.",
    Moderate: "This area has a mix of pressures. Some factors, such as long commutes or early starts, may squeeze sleep time for part of the workforce, even if others are better off.",
    Lower: "Several pressures that are associated with short sleep show up together here: long commutes, very early starts, or lower incomes. Workers may have less control over when and how much they can sleep."
  };

  // The style cards are also included to make sure the style css is still applied 
  results.innerHTML = `
    <h2>${data.place || "Unknown location"}</h2>
    <p>ZIP code ${zip}</p>
    <div class="card"><div class="value">$${data.income.toLocaleString()}</div>Median household income</div>
    <div class="card"><div class="value">${data.long_commute}%</div>Workers with a 45+ minute commute</div>
    <div class="card"><div class="value">${data.overnight_start}%</div>Workers leaving home midnight to 5 a.m.</div>

    <button id="scoreBtn">Calculate Sleep-Score</button>

    <div id="scoreResult" hidden>
      <div class="score-big">${data.score}<span>/100</span></div>
      <p class="score-label">${data.score_label} sleep opportunity</p>

      <div class="card info">
        <h3>What is Sleep-Score?</h3>
        <p>Sleep-Score is a 0 to 100 estimate of how much room the people in an area have to get healthy sleep, based on commute, work schedules, and income. Higher means fewer pressures on sleep. It describes an area, not any one person.</p>
      </div>

      <div class="card info">
        <h3>How was it calculated?</h3>
        <p>Each topic was labeled an indicator. These indicators were then wheighed from 0 - 100 to give us a calculataion:</p>
        <ul>
          <li>Commute (40%): ${data.long_commute}% have a 45+ minute commute, sub-score ${data.parts.commute}. 0% scores 100; 40% or more scores 0.</li>
          <li>Work start time (35%): ${data.overnight_start}% leave home midnight to 5 a.m., sub-score ${data.parts.schedule}. 0% scores 100; 10% or more scores 0.</li>
          <li>Income (25%): $${data.income.toLocaleString()}, sub-score ${data.parts.income}. $120,000 or more scores 100; $30,000 or less scores 0.</li>
        </ul>
        <p>The cutoffs and wheights for the calculations are very vague and not intented to be fully interperted yet. There will be more calculations based on 
           several other factors that the development team is still yet to introduce. The sleep-score at the moment is a test product of a very minimal amount of social facotrs that induce sleep. </p>
      </div>
      
      
      <div class="card info">
        <h3>What impacts it might have</h3>
        <p>${impacts[data.score_label]}</p>
        <p>These patterns are associations in area averages. They don't show what causes poor sleep for any individual. Policies like transit investment, predictable shift scheduling, and remote work options could shift the numbers.</p>
        <p> The ultimate goal of this score is to bring to light the multiple underlying factors in our sleep habits and restrictions that go unoticed in our day to day life. <p> 
      </div>
    </div>
  `;
  // ---- Click "Calculate Sleep-Score": reveal the score and explanation ----
  document.getElementById("scoreBtn").addEventListener("click", () => {
    const box = document.getElementById("scoreResult");
    box.hidden = false;                                          // show the hidden section
    box.scrollIntoView({ behavior: "smooth", block: "start" });  // scroll down to it
  });

});