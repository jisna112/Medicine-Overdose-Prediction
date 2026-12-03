/* ==========================================================================
   jQuery Interactive Helpers for Medicine Overdose Risk Prediction System
   ========================================================================== */

$(function () {
  // 1. Live Daily Dose Calculator on the Prediction Form
  function updateLiveDosePreview() {
    var $dosage = $("#id_dosage_mg");
    var $freq = $("#id_frequency_per_day");
    var $weight = $("#id_weight_kg");
    var $med = $("#id_medicine_name");

    if (!$dosage.length || !$freq.length) return;

    var dose = parseFloat($dosage.val()) || 0;
    var freq = parseInt($freq.val(), 10) || 0;
    var weight = parseFloat($weight.val()) || 0;
    var totalDaily = dose * freq;
    var perKg = weight > 0 ? totalDaily / weight : 0;

    $("#liveTotalDailyDose").text(totalDaily.toFixed(2) + " mg/day");
    $("#liveDosePerKg").text(perKg.toFixed(3) + " mg/kg/day");

    if (typeof window.MEDICINE_CATALOG_META !== "undefined" && $med.val()) {
      var meta = window.MEDICINE_CATALOG_META[$med.val()];
      if (meta) {
        $("#liveMedCategory").text(meta.category);
        $("#liveTypicalSingle").text(meta.typical_single_mg + " mg");
      }
    }
  }

  $("#id_dosage_mg, #id_frequency_per_day, #id_weight_kg, #id_medicine_name").on(
    "input change",
    updateLiveDosePreview
  );
  updateLiveDosePreview();

  // Quick-fill typical single dose helper button (informational convenience only)
  $("#btnFillTypicalDose").on("click", function () {
    var medName = $("#id_medicine_name").val();
    if (typeof window.MEDICINE_CATALOG_META !== "undefined" && window.MEDICINE_CATALOG_META[medName]) {
      $("#id_dosage_mg").val(window.MEDICINE_CATALOG_META[medName].typical_single_mg);
      updateLiveDosePreview();
    }
  });

  // 2. Client-side validation feedback on Prediction Form before submit
  $("#predictionForm").on("submit", function (e) {
    var dose = parseFloat($("#id_dosage_mg").val());
    var weight = parseFloat($("#id_weight_kg").val());
    var age = parseInt($("#id_age").val(), 10);
    var ack = $("#id_acknowledge_disclaimer").is(":checked");

    var errors = [];
    if (isNaN(age) || age < 1 || age > 120) errors.push("Age must be between 1 and 120.");
    if (isNaN(weight) || weight < 5 || weight > 350) errors.push("Weight must be between 5 and 350 kg.");
    if (isNaN(dose) || dose <= 0) errors.push("Dosage must be greater than 0 mg.");
    if (!ack) errors.push("Please acknowledge the academic non-clinical disclaimer before predicting.");

    if (errors.length > 0) {
      e.preventDefault();
      var $box = $("#clientValidationAlert");
      $box.removeClass("d-none").html(
        "<strong>Please fix the following:</strong><ul class='mb-0 mt-1'>" +
          errors.map(function (err) { return "<li>" + err + "</li>"; }).join("") +
          "</ul>"
      );
      $("html, body").animate({ scrollTop: $box.offset().top - 90 }, 250);
    } else {
      $("#btnRunPrediction").prop("disabled", true).html(
        '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Evaluating Model...'
      );
    }
  });

  // 3. jQuery live table filter on Doctor/Admin tables
  $("#liveTableSearch").on("keyup", function () {
    var query = $(this).val().toLowerCase();
    $(".filterable-row").each(function () {
      var text = $(this).text().toLowerCase();
      $(this).toggle(text.indexOf(query) !== -1);
    });
  });

  // 4. Load Patient Dashboard Charts via AJAX if canvas exists
  if ($("#patientRiskDoughnut").length && typeof Chart !== "undefined") {
    $.getJSON("/api/patient/charts/", function (data) {
      var counts = data.risk_counts || { Low: 0, Moderate: 0, High: 0 };
      new Chart(document.getElementById("patientRiskDoughnut"), {
        type: "doughnut",
        data: {
          labels: ["Low Risk", "Moderate Risk", "High Risk"],
          datasets: [
            {
              data: [counts.Low, counts.Moderate, counts.High],
              backgroundColor: ["#198754", "#ffc107", "#dc3545"],
              borderWidth: 2,
              borderColor: "#ffffff",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom" },
          },
        },
      });

      var timeline = data.timeline || [];
      if ($("#patientTimelineChart").length) {
        new Chart(document.getElementById("patientTimelineChart"), {
          type: "bar",
          data: {
            labels: timeline.map(function (item) { return item.label; }),
            datasets: [
              {
                label: "High Risk Prob (%)",
                data: timeline.map(function (item) { return item.prob_high; }),
                backgroundColor: "rgba(220, 53, 69, 0.78)",
              },
              {
                label: "Moderate Risk Prob (%)",
                data: timeline.map(function (item) { return item.prob_moderate; }),
                backgroundColor: "rgba(255, 193, 7, 0.8)",
              },
              {
                label: "Low Risk Prob (%)",
                data: timeline.map(function (item) { return item.prob_low; }),
                backgroundColor: "rgba(25, 135, 84, 0.78)",
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              x: { stacked: true },
              y: { stacked: true, max: 100, title: { display: true, text: "Probability (%)" } },
            },
            plugins: { legend: { position: "bottom" } },
          },
        });
      }
    });
  }

  // 5. Load Admin Dashboard Charts via AJAX if canvas exists
  if ($("#adminRiskChart").length && typeof Chart !== "undefined") {
    $.getJSON("/api/admin/charts/", function (data) {
      var counts = data.risk_counts || { Low: 0, Moderate: 0, High: 0 };
      new Chart(document.getElementById("adminRiskChart"), {
        type: "doughnut",
        data: {
          labels: ["Low Risk", "Moderate Risk", "High Risk"],
          datasets: [
            {
              data: [counts.Low, counts.Moderate, counts.High],
              backgroundColor: ["#198754", "#ffc107", "#dc3545"],
              borderWidth: 2,
              borderColor: "#ffffff",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "bottom" } },
        },
      });

      var meds = data.top_medicines || [];
      if ($("#adminMedicineChart").length) {
        new Chart(document.getElementById("adminMedicineChart"), {
          type: "bar",
          data: {
            labels: meds.map(function (m) { return m.medicine_name; }),
            datasets: [
              {
                label: "Predictions Count",
                data: meds.map(function (m) { return m.total; }),
                backgroundColor: "#0b5ed7",
                borderRadius: 6,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
            plugins: { legend: { display: false } },
          },
        });
      }
    });
  }
});
