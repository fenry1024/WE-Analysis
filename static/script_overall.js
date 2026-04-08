document.addEventListener('DOMContentLoaded', () => {
    const BASE_URL = `${window.location.protocol}//${window.location.hostname}:443`;//https://minipc1.informatik.tu-chemnitz.de  
    //Nav
    const elems = document.querySelectorAll('.sidenav');
    M.Sidenav.init(elems);
    const modals = document.querySelectorAll('.modal');
    M.Modal.init(modals);
    
    // Frist Part
    const yearRangeStart1 = document.getElementById('yearRangeStart1');
    const yearRangeEnd1 = document.getElementById('yearRangeEnd1');
    const selectedYearStartLabel1 = document.getElementById('selectedYearStart1');
    const selectedYearEndLabel1 = document.getElementById('selectedYearEnd1');
    const updateBubbleBtn1 = document.getElementById('updateBubbleBtn1');
    const topicSelect1 = document.getElementById('topicSelect1');
    const papersList1 = document.getElementById('papersList1');

    async function fetchTopics(year) {
        try {
        const response = await fetch(`${BASE_URL}/topics_papers/${year}/topics`);
        if (!response.ok) throw new Error("Failed to fetch topics");
        return await response.json();
        } catch (error) {
        console.error("Error fetching topics:", error);
        }
    }
    async function fetchPapersByYear(year) {
      try {
          const response = await fetch(`${BASE_URL}/topics_papers/${year}/papers_info`);
          if (!response.ok) throw new Error("Failed to fetch papers");
          return await response.json();
      } catch (error) {
          console.error("Error fetching papers:", error);
      }
    }
    async function fetchCurrentYear() {
      try {
        const response = await fetch(`${BASE_URL}/authors/get_current_year`);
        if (!response.ok) throw new Error("Failed to fetch current year");
        const data = await response.json();
        return data.current_year;
      } catch (error) {
        console.error("Error fetching current year:", error);
        return 2024; 
      }
    }
    async function fetchBubblesMulti(startYear, endYear) {
      try {
          const response = await fetch(`${BASE_URL}/match_t_p/${startYear}/${endYear}/topics-papers-bubble`);
          if (!response.ok) throw new Error("Failed to fetch bubble data");
          return await response.json();
      } catch (error) {
          console.error("Error fetching bubbles:", error);
      }
    }
    
    async function fetchTopicsMulti(startYear, endYear) {
        try {
            const response = await fetch(`${BASE_URL}/topics_papers/${startYear}/${endYear}/topics`);
            if (!response.ok) throw new Error("Failed to fetch topics");
            return await response.json();
        } catch (error) {
            console.error("Error fetching topics:", error);
        }
    }
    async function fetchPapersMulti(startYear, endYear, topic) {
        try {
            const response = await fetch(`${BASE_URL}/match_t_p/${startYear}/${endYear}/${topic}/papers`);
            if (!response.ok) throw new Error("Failed to fetch papers");
            return await response.json();
        } catch (error) {
            console.error("Error fetching papers:", error);
        }
    }
    async function updateTopicSelect1(startYear, endYear) {
        const data = await fetchTopicsMulti(startYear, endYear);
        if (!data || data.error) return;
    
        topicSelect1.innerHTML = '<option value="">-- select --</option>';
        data.topics.forEach((topic) => {
            const option = document.createElement('option');
            option.value = topic;
            option.textContent = topic;
            topicSelect1.appendChild(option);
        });
        M.FormSelect.init(topicSelect1);
    }
    async function updateTagCloud1(startYear, endYear) {
      const data = await fetchBubblesMulti(startYear, endYear);
      if (!data || data.error) return;
      console.log("number of topics: ", data.bubbles.length)
      const container = document.getElementById("tagCloudContainer1");
      const width = container.clientWidth || 1000;
      const height = container.clientHeight || 500;
      const truncateText = (text, maxLength = 22) => 
        text.length > maxLength ? text.substring(0, maxLength) + "..." : text;
      const svg = d3.select("#tagCloudContainer1")
        .html("")
        .append("svg")
        .attr("width", "100%")
        .attr("height", "100%")
        .attr("viewBox", `0 0 ${width} ${height}`) 
        .attr("preserveAspectRatio", "xMidYMid meet"); 
      const colorScale = d3.scaleOrdinal(d3.schemeCategory10);
      const words = data.bubbles
        .filter(bubble => bubble.size > 0)
        .sort((a, b) => b.size - a.size)  
        .slice(0, 100)  
        .map((bubble) => ({
            text: bubble.topic,
            size: bubble.size //Math.max(8, bubble.size * 1.5),
        }));
    
      const layout = d3.layout.cloud()
        .size([width * 1.5, height * 1.5])
        .canvas(() => {
          const canvas = document.createElement("canvas");
          return canvas.getContext("2d", { willReadFrequently: true }).canvas;
        })
        .words(words)
        .padding(2)
        .rotate(() => (Math.random() > 0.5 ? 0 : 45))
        .fontSize((d) => Math.max(d.size, 3))
        .spiral("rectangular")
        .on("end", draw);
    
      layout.start();
      function draw(words) {
        d3.select("body").selectAll(".tag-tooltip-1").remove();
        words.sort((a, b) => b.size - a.size); 
        const tooltip = d3.select("body")
            .append("div")
            .attr("class", "tag-tooltip-1")
            .style("position", "absolute")
            .style("background", "rgba(0, 0, 0, 0.7)")
            .style("color", "#fff")
            .style("padding", "5px 10px")
            .style("border-radius", "5px")
            .style("font-size", "14px")
            .style("display", "none")
            .style("pointer-events", "none");
        const g = svg.append("g")
            .attr("transform", `translate(${width / 2}, ${height / 2})`);
        g.selectAll("text")
            .data(words)
            .enter()
            .append("text")
            .style("font-size", (d) => `${d.size}px`)
            .style("fill", (d) => colorScale(d.text))
            .attr("text-anchor", "middle")
            .attr("transform", (d) => `translate(${d.x}, ${d.y}) rotate(${d.rotate})`)
            .text((d) => truncateText(d.text))
            .on("click", (event, d) => {
                topicSelect1.value = d.text;
                topicSelect1.dispatchEvent(new Event("change"));
            })
            .on("mouseover", function (event, d) {
              tooltip.style("display", "block")
                  .html(`<strong>${d.text}</strong><br>Papers: ${d.size}`)
                  .style("left", (event.pageX + 10) + "px")
                  .style("top", (event.pageY - 20) + "px");
              d3.select(this).style("cursor", "pointer");
            })
            .on("mousemove", function (event) {
              tooltip.style("left", (event.pageX + 10) + "px")
                  .style("top", (event.pageY - 20) + "px");
            })
            .on("mouseout", function () {
              tooltip.style("display", "none");  
              d3.select(this).style("cursor", "default");
            })
            .on("touchstart", function (event, d) {
              tooltip.style("display", "block")
                  .html(`<strong>${d.text}</strong><br>Papers: ${d.size}`)
                  .style("left", (event.touches[0].pageX + 10) + "px")
                  .style("top", (event.touches[0].pageY - 20) + "px");
            })
            .on("touchmove", function (event) {
                tooltip.style("left", (event.touches[0].pageX + 10) + "px")
                    .style("top", (event.touches[0].pageY - 20) + "px");
            })
            .on("touchend", function () {
                tooltip.style("display", "none");
            });
            //.append("title")
            //.text(d => `${d.text}\nPapers: ${d.size}`);

        const zoom = d3.zoom()
            .scaleExtent([0.5, 3]) 
            .on("zoom", function (event) {
                g.attr("transform", event.transform);
            });

        svg.call(zoom);
      }
    }
    async function updatePapersList1(startYear, endYear, topic) {
        const data = await fetchPapersMulti(startYear, endYear, topic);
        if (!data || !data.papers || data.papers.length === 0) {
            papersList1.innerHTML = '<p> 0 Paper! </p>';
            return;
        }
        const topicLink = `<a href="/WE-Analysis/topics?topic=${encodeURIComponent(topic)}" target="_blank" rel="noopener noreferrer">${topic}</a>`;
        papersList1.innerHTML = `<h6>${startYear}-${endYear} - ${topicLink} - ${data.papers.length} Papers: </h6>`;
        const ul = document.createElement('ul');
    
        data.papers.forEach((paper) => {
            const li = document.createElement('li');
            const link = document.createElement('a');
            link.href = paper.doi;
            link.textContent = paper.title;
            link.target = "_blank"; 
            link.rel = "noopener noreferrer"; 
            li.innerHTML = `<strong>-- </strong>`;
            li.appendChild(link);
            ul.appendChild(li);
        });
    
        papersList1.appendChild(ul);
    }
    
    async function initialize1() {
        const currentYear = await fetchCurrentYear();
        yearRangeStart1.max = currentYear;
        yearRangeEnd1.max = currentYear;
        yearRangeStart1.value = 2015;
        yearRangeEnd1.value = currentYear;
    
        selectedYearStartLabel1.innerText = 2015;
        selectedYearEndLabel1.innerText = currentYear;
    
        M.FormSelect.init(topicSelect1);
        await updateTagCloud1(yearRangeStart1.value,yearRangeEnd1.value);
        await updateTopicSelect1(yearRangeStart1.value,yearRangeEnd1.value);
        
    }
    
    updateBubbleBtn1.addEventListener('click', () => {
        const startYear = yearRangeStart1.value;
        const endYear = yearRangeEnd1.value;
        papersList1.innerHTML = '<p class="grey-text">Select a topic to see the papers.</p>';
     
        updateTagCloud1(startYear, endYear);
        updateTopicSelect1(startYear, endYear);
    });
    topicSelect1.addEventListener('change', async (e) => {
      const selectedTopic = e.target.value;
      const startYear = yearRangeStart1.value;
      const endYear = yearRangeEnd1.value;
      await updatePapersList1(startYear,endYear, selectedTopic);
    });
    yearRangeStart1.addEventListener("input", () => {
      selectedYearStartLabel1.textContent = yearRangeStart1.value;
      yearRangeEnd1.min = yearRangeStart1.value;
      if (parseInt(yearRangeEnd1.value) < parseInt(yearRangeStart1.value) || parseInt(selectedYearEndLabel1.textContent) < parseInt(selectedYearStartLabel1.textContent)) {
        yearRangeEnd1.value = yearRangeStart1.value;
        selectedYearEndLabel1.textContent = yearRangeStart1.value;
      }
    });
    yearRangeEnd1.addEventListener("input", () => {
      if (parseInt(yearRangeEnd1.value) < parseInt(yearRangeStart1.value)) {
        yearRangeEnd1.value = yearRangeStart1.value;
        selectedYearEndLabel1.textContent = yearRangeStart1.value;
      }
      else {
        selectedYearEndLabel1.textContent = yearRangeEnd1.value;}
    });
    
    // Second Part
    const yearRangeStart2 = document.getElementById('yearRangeStart2');
    const yearRangeEnd2 = document.getElementById('yearRangeEnd2');
    const selectedYearStartLabel2 = document.getElementById('selectedYearStart2');
    const selectedYearEndLabel2 = document.getElementById('selectedYearEnd2');
    const updateBubbleBtn2 = document.getElementById('updateBubbleBtn2');
    const topicSelect2 = document.getElementById('topicSelect2');
    const papersList2 = document.getElementById('papersList2');
  
    async function fetchBubblesMulti2(startYear, endYear) {
        try {
        const response = await fetch(`${BASE_URL}/match_t_p/${startYear}/${endYear}/topics-citation-bubble`);
        if (!response.ok) throw new Error("Failed to fetch bubble data");
        return await response.json();
        } catch (error) {
        console.error("Error fetching bubbles:", error);
        }
    }
    yearRangeStart2.addEventListener("input", () => {
      selectedYearStartLabel2.textContent = yearRangeStart2.value;
      yearRangeEnd2.min = yearRangeStart2.value;
      if (parseInt(yearRangeEnd2.value) < parseInt(yearRangeStart2.value) || parseInt(selectedYearEndLabel2.textContent) < parseInt(selectedYearStartLabel2.textContent)) {
        yearRangeEnd2.value = yearRangeStart2.value;
        selectedYearEndLabel2.textContent = yearRangeStart2.value;
      }
    });
    yearRangeEnd2.addEventListener("input", () => {
      if (parseInt(yearRangeEnd2.value) < parseInt(yearRangeStart2.value)) {
        yearRangeEnd2.value = yearRangeStart2.value;
        selectedYearEndLabel2.textContent = yearRangeStart2.value;
      }
      else {
        selectedYearEndLabel2.textContent = yearRangeEnd2.value;}
    });
    topicSelect2.addEventListener('change', async (e) => {
      const selectedTopic = e.target.value;
      const startYear = yearRangeStart2.value;
      const endYear = yearRangeEnd2.value;
      await updatePapersList2(startYear,endYear, selectedTopic);
    });
    updateBubbleBtn2.addEventListener('click', () => {
      const startYear = yearRangeStart2.value;
      const endYear = yearRangeEnd2.value;
      papersList2.innerHTML = '<p class="grey-text">Select a topic to see the papers.</p>';

      updateTagCloud2(startYear, endYear);
      updateTopicSelect2(startYear, endYear);
    });

    async function updateTagCloud2(startYear, endYear) {
      const data = await fetchBubblesMulti2(startYear, endYear);
      if (!data || data.error) return;
    
      console.log("number of topics: ", data.bubbles.length)
      const container = document.getElementById("tagCloudContainer2");
      const width = container.clientWidth || 1000;
      const height = container.clientHeight || 500;
      const truncateText = (text, maxLength = 22) => 
        text.length > maxLength ? text.substring(0, maxLength) + "..." : text;
      const svg = d3.select("#tagCloudContainer2")
        .html("")
        .append("svg")
        .attr("width", "100%")
        .attr("height", "100%")
        .attr("viewBox", `0 0 ${width} ${height}`) 
        .attr("preserveAspectRatio", "xMidYMid meet"); 
    
      const colorScale = d3.scaleOrdinal(d3.schemeCategory10);
    
      const words = data.bubbles
        .filter(bubble => bubble.size > 0)  
        .sort((a, b) => b.size - a.size)  
        .slice(0, 70)  
        .map((bubble) => ({
            text: bubble.topic,
            size: bubble.size * 0.6, //Math.max(2, bubble.size * 1.2),
            originalSize: bubble.size
        }));
    
      const layout = d3.layout.cloud()
        .size([width*1.5, height*1.5])
        .canvas(() => {
          const canvas = document.createElement("canvas");
          return canvas.getContext("2d", { willReadFrequently: true }).canvas;
        })
        .words(words)
        .padding(2)
        .rotate(() => (Math.random() > 0.5 ? 0 : 45))
        .fontSize((d) => Math.max(d.size, 3))
        .spiral("rectangular")
        .on("end", draw);
    
      layout.start();
      function draw(words) {
        d3.select("body").selectAll(".tag-tooltip-2").remove();
        words.sort((a, b) => b.size - a.size); 
        const tooltip = d3.select("body")
            .append("div")
            .attr("class", "tag-tooltip-2")
            .style("position", "absolute")
            .style("background", "rgba(0, 0, 0, 0.7)")
            .style("color", "#fff")
            .style("padding", "5px 10px")
            .style("border-radius", "5px")
            .style("font-size", "14px")
            .style("display", "none")
            .style("pointer-events", "none");
        const g = svg.append("g")
            .attr("transform", `translate(${width / 2}, ${height / 2})`);
        g.selectAll("text")
            .data(words)
            .enter()
            .append("text")
            .style("font-size", (d) => `${d.size}px`)
            .style("fill", (d) => colorScale(d.text))
            .attr("text-anchor", "middle")
            .attr("transform", (d) => `translate(${d.x}, ${d.y}) rotate(${d.rotate})`)
            .text((d) => truncateText(d.text))
            .on("click", (event, d) => {
                topicSelect2.value = d.text;
                topicSelect2.dispatchEvent(new Event("change"));
            })
            .on("mouseover", function (event, d) {
              tooltip.style("display", "block")
                  .html(`<strong>${d.text}</strong><br>Cited ${d.originalSize} times`)
                  .style("left", (event.pageX + 10) + "px")
                  .style("top", (event.pageY - 20) + "px");
              d3.select(this).style("cursor", "pointer");
            })
            .on("mousemove", function (event) {
              tooltip.style("left", (event.pageX + 10) + "px")
                  .style("top", (event.pageY - 20) + "px");
            })
            .on("mouseout", function () {
              tooltip.style("display", "none");   
              d3.select(this).style("cursor", "default");
            })
            .on("touchstart", function (event, d) {
              tooltip.style("display", "block")
                  .html(`<strong>${d.text}</strong><br>Cited ${d.originalSize} times`)
                  .style("left", (event.touches[0].pageX + 10) + "px")
                  .style("top", (event.touches[0].pageY - 20) + "px");
            })
            .on("touchmove", function (event) {
                tooltip.style("left", (event.touches[0].pageX + 10) + "px")
                    .style("top", (event.touches[0].pageY - 20) + "px");
            })
            .on("touchend", function () {
                tooltip.style("display", "none");
            });
            //.append("title")
            //.text(d => `${d.text}\nCited ${d.originalSize} times`);
        const zoom = d3.zoom()
            .scaleExtent([0.5, 3]) 
            .on("zoom", function (event) {
                g.attr("transform", event.transform);
            });

        svg.call(zoom);
      }
    }
    async function updateTopicSelect2(startYear, endYear) {
      const data = await fetchTopicsMulti(startYear, endYear);
      if (!data || data.error) return;
  
      topicSelect2.innerHTML = '<option value="">-- select --</option>';
      data.topics.forEach((topic) => {
        const option = document.createElement('option');
        option.value = topic;
        option.textContent = topic;
        topicSelect2.appendChild(option);
      });
      M.FormSelect.init(topicSelect2);
    }
    async function updatePapersList2(startYear, endYear, topic) {
      const data = await fetchPapersMulti(startYear, endYear, topic);
      console.log("Papers list data:", data);
      if (!data || !data.papers|| data.papers.length === 0) {
        papersList2.innerHTML = '<p> 0 Paper! </p>';
        return;
      }
      const topicLink = `<a href="/WE-Analysis/topics?topic=${encodeURIComponent(topic)}" target="_blank" rel="noopener noreferrer">${topic}</a>`;
      papersList2.innerHTML = `<h6>${startYear}-${endYear} - ${topicLink} - ${data.papers.length} Papers: </h6>`;
      const ul = document.createElement('ul');
      data.papers.sort((a, b) => b.citation - a.citation);
      data.papers.forEach((paper) => {
        const li = document.createElement('li');
        const link = document.createElement('a');
        li.innerHTML = `<strong>-- </strong><em>Cited ${paper.citation} times </em>`;
        link.href = paper.doi;
        link.textContent = `Paper: ${paper.title}`;
        link.target = "_blank";
        link.rel = "noopener noreferrer"; 
        
        li.appendChild(link);
        ul.appendChild(li);
      });

      papersList2.appendChild(ul); 
    }
    async function initialize2() {
      const currentYear = await fetchCurrentYear();
      yearRangeStart2.max = currentYear;
      yearRangeEnd2.max = currentYear;
      yearRangeStart2.value = 2015;
      yearRangeEnd2.value = currentYear;
  
      selectedYearStartLabel2.innerText = 2015;
      selectedYearEndLabel2.innerText = currentYear;
  
      M.FormSelect.init(topicSelect2);
      await updateTagCloud2(yearRangeStart2.value,yearRangeEnd2.value);
      await updateTopicSelect2(yearRangeStart2.value,yearRangeEnd2.value);
    }
    const navLinks = document.querySelectorAll('nav ul li a');
    navLinks.forEach(link => {
      link.addEventListener('click', (event) => {
        event.preventDefault();
        const targetId = link.getAttribute('href').substring(1); 
        const targetSection = document.getElementById(targetId);

        if (targetSection) {
          window.scrollTo({
            top: targetSection.offsetTop - 50, 
            behavior: 'smooth'
          });
        }
      });
    });
    
    // Thrid Part
    const startYearRange = document.getElementById("startYearRange");
    const endYearRange = document.getElementById("endYearRange");
    const startYearText = document.getElementById("startYearText");
    const endYearText = document.getElementById("endYearText");
    const updateChartButton = document.getElementById("updateChartButton");
    const lineChartCanvas = document.getElementById("lineChart");
    let lineChart;
    startYearText.textContent = startYearRange.value;
    endYearText.textContent = endYearRange.value;

    startYearRange.addEventListener("input", () => {
      startYearText.textContent = startYearRange.value;
      endYearRange.min = startYearRange.value;
      if (parseInt(endYearRange.value) < parseInt(startYearRange.value)|| parseInt(endYearText.textContent) < parseInt(startYearText.textContent)) {
        endYearRange.value = startYearRange.value;
        endYearText.textContent = endYearRange.value;
      }
    });

    endYearRange.addEventListener("input", () => {
      endYearText.textContent = endYearRange.value;
    });

    updateChartButton.addEventListener("click", async () => {
      const startYear = parseInt(startYearRange.value);
      const endYear = parseInt(endYearRange.value);
      if (startYear > endYear) {
        alert("Start year must be less than or equal to end year.");
        return;
      }
      try {
        const response = await fetch(`/topics_papers/${startYear}/${endYear}/topics-papers`);
        const data = await response.json();
        if (data.error) {
          alert(data.error);
          return;
        }
        updateLineChart(startYear, endYear);
      } catch (error) {
        console.error("Error fetching data:", error);
        alert("Failed to fetch data. Please try again.");
      }
    });

    async function updateLineChart(startYear,endYear) {
      const response = await fetch(`${BASE_URL}/topics_papers/${startYear}/${endYear}/topics-papers`);
      const data = await response.json();
      if (data.error) {
        alert(data.error);
        return;
      }
      const chartData = data.data;
      const years = chartData.map(item => item.year);
      const topicsCounts = chartData.map(item => item.topics);
      const papersCounts = chartData.map(item => item.papers);
      const citationSum = chartData.map(item => item.citation);
      const authorSum = chartData.map(item => item.authors);
      if (lineChart) {
        lineChart.destroy(); 
      }
      lineChart = new Chart(lineChartCanvas, {
        type: "line",
        data: {
          labels: years,
          datasets: [
            {
              label: "Number of Topics",
              data: topicsCounts,
              borderColor: "rgba(54, 162, 235, 1)",
              backgroundColor: "rgba(54, 162, 235, 0.2)",
              borderWidth: 2,
              fill: true,
              pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
            },
            {
              label: "Number of Papers",
              data: papersCounts,
              borderColor: "rgba(255, 99, 132, 1)",
              backgroundColor: "rgba(255, 99, 132, 0.2)",
              borderWidth: 2,
              fill: true,
              pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
            },
            {
              label: "Number of times cited ",
              data: citationSum,
              borderColor: "rgba(75, 192, 192, 1)",
              backgroundColor: "rgba(75, 192, 192, 0.2)",
              borderWidth: 2,
              fill: true,
              pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
            },
            {
              label: "Number of authors ",
              data: authorSum,
              borderColor: "rgba(153, 102, 255, 1)",
              backgroundColor: "rgba(153, 102, 255, 0.2)",
              borderWidth: 2,
              fill: true,
              pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              display: true,
              position: "top",
            },
            tooltip: {
              callbacks: {
                  label: function (tooltipItem) {
                      const datasetIndex = tooltipItem.datasetIndex;
                      const value = tooltipItem.raw;
  
                      if (datasetIndex === 2) {
                          return `Cited ${value} times`; 
                      }
                  }
              }
            }
          },
          scales: {
            x: {
              title: {
                display: true,
                text: "Year",
              },
            },
            y: {
              title: {
                display: true,
                text: "Count",
              },
              beginAtZero: true,
            },
          },
          onClick: async (event) => {
            const listContainer = document.getElementById("paperOrTopicList");
            listContainer.innerHTML = ""; 
            const points = lineChart.getElementsAtEventForMode(
                event,
                'nearest',
                { intersect: true },
                false
            );
            if (points.length === 1) {
                const point = points[0];
                const index = point.index;
                const year = years[index];
                const isTopic = point.datasetIndex === 0; 
                const isAuthor = point.datasetIndex === 3;
                // Topic list
                if (isTopic) {
                  const topics = await fetchTopics(year);
                  if (topics.topics.length>0) {
                      listContainer.innerHTML = `<h6>Year: ${year} - ${topics.topics.length} Topics: </h6>`;
                      const ul = document.createElement("ul");
                      topics.topics.forEach((topic) => {
                          const li = document.createElement("li");
                          li.textContent = `Topic: ${topic}`;
                          ul.appendChild(li);
                      });
                      listContainer.appendChild(ul);
                  } else {
                      listContainer.innerHTML += "<p>No topics found.</p>";
                  }
                } 
                // Author Paper list
                else if (isAuthor){
                  const response_author = await fetch(`${BASE_URL}/authors/${year}/authors-year`);
                  const author = await response_author.json();
                  if (author.error) {
                    alert(author.error);
                    return;
                  }
                  listContainer.innerHTML = `<h6 style="display: block; text-align: center;">Year: ${year} - ${author.num_authors} Authors</h6>`;
                  const ul = document.createElement("ul");
                  // co-authors
                  if (author["co-authors"].length > 0) {
                      const coAuthorsHeader = document.createElement("li");
                      num_co_paper = author["co-authors"].length
                      if (year===2024){num_co_paper=num_co_paper+1}
                      coAuthorsHeader.innerHTML = `<h6><strong style="display: block; text-align: center;">${num_co_paper} Co-authored Papers:</strong></h6>`;
                      ul.appendChild(coAuthorsHeader);
                      author["co-authors"].forEach((item) => {
                        const li = document.createElement("li");
                        li.innerHTML = `-- <a href=${item.doi}" target="_blank" style="marginBottom:2px">Paper: ${item.paper}</a>  <br>  <em>Author: ${item.authors}</em> <p>`;
                        ul.appendChild(li);
                      });
                  } else {
                      const noCoAuthors = document.createElement("li");
                      noCoAuthors.textContent = "No Co-Author papers found.";
                      ul.appendChild(noCoAuthors);
                  }
                  // sole-authors
                  if (author["sole-authors"].length > 0) {
                      const soleAuthorsHeader = document.createElement("li");
                      soleAuthorsHeader.innerHTML = `<h6><strong style="display: block; text-align: center;">${author["sole-authors"].length} Sole-authored Papers:</strong></h6>`;
                      ul.appendChild(soleAuthorsHeader);

                      author["sole-authors"].forEach((item) => {
                          const li = document.createElement("li");
                          li.innerHTML = `-- <a href=${item.doi}" target="_blank" style="marginBottom:2px">Paper: ${item.paper}</a><br>  <em>Author: ${item.authors}</em> <p>`;
                          ul.appendChild(li);
                      });
                  } else {
                      const noSoleAuthors = document.createElement("li");
                      noSoleAuthors.textContent = "No Sole-Author papers found.";
                      ul.appendChild(noSoleAuthors);
                  }

                  listContainer.appendChild(ul);
                } else {
                    const papers = await fetchPapersByYear(year);
                    if (papers.papers.length>0) {
                        listContainer.innerHTML = `<h6>Year: ${year} - ${papers.papers.length} Papers: </h6>`;
                        const ul = document.createElement("ul");
                        papers.papers.sort((a, b) => b.citation - a.citation);
                        papers.papers.forEach((paper) => {
                            const li = document.createElement("li");
                            const link = document.createElement("a");
                            const citation = document.createElement("em");
                            citation.textContent = ` -- Cited ${paper.citation} times `;
                            citation.style.marginLeft = "10px";
                            link.href = paper.doi;
                            link.textContent = `Paper: ${paper.title}`;
                            link.target = "_blank";
                            link.rel = "noopener noreferrer";
                            
                            li.appendChild(citation);
                            li.appendChild(link);
                            ul.appendChild(li);
                        });
                        listContainer.appendChild(ul);
                    } else {
                        listContainer.innerHTML += "<p>No papers found.</p>";
                    }
                }
            } else if (points.length >= 2) {
                for (const point of points) {
                    const index = point.index;
                    const year = years[index];
                    const isTopic = point.datasetIndex === 0;
                    const isAuthor = point.datasetIndex === 3;
        
                    if (isTopic) {
                        const topics = await fetchTopics(year);
                        if (topics.topics.length>0) {
                            listContainer.innerHTML = `<h6>Year: ${year} - ${topics.topics.length} Topics: </h6>`;
                            const ul = document.createElement("ul");
                            topics.topics.forEach((topic) => {
                                const li = document.createElement("li");
                                li.textContent = `Topic: ${topic}`;
                                ul.appendChild(li);
                            });
                            listContainer.appendChild(ul);
                        } else {
                            listContainer.innerHTML += `<p>No topics found for year ${year}.</p>`;
                        }
                    } else if (isAuthor){
                        const response_author = await fetch(`${BASE_URL}/authors/${year}/authors-year`);
                        const author = await response_author.json();
                        if (author.error) {
                          alert(author.error);
                          return;
                        }
                        listContainer.innerHTML = `<h6 style="display: block; text-align: center;">Year: ${year} - ${author.num_authors} Authors</h6>`;
                        const ul = document.createElement("ul");
      
                        if (author["co-authors"].length > 0) {
                            const coAuthorsHeader = document.createElement("li");
                            num_co_paper = author["co-authors"].length
                            if (year===2024){num_co_paper=num_co_paper+1}
                            coAuthorsHeader.innerHTML = `<h6><strong style="display: block; text-align: center;">${num_co_paper} Co-authored Papers:</strong></h6>`;
                            ul.appendChild(coAuthorsHeader);
      
                            author["co-authors"].forEach((item) => {
                                const li = document.createElement("li");
                                li.innerHTML = `-- <a href=${item.doi} target="_blank" style="marginBottom:2px">Paper: ${item.paper}</a><br> <em> Author: ${item.authors}</em> <p>`;
                                ul.appendChild(li);
                            });
                        } else {
                            const noCoAuthors = document.createElement("li");
                            noCoAuthors.textContent = "No Co-Author papers found.";
                            ul.appendChild(noCoAuthors);
                        }
      
                        if (author["sole-authors"].length > 0) {
                            const soleAuthorsHeader = document.createElement("li");
                            soleAuthorsHeader.innerHTML = `<h6><strong style="display: block; text-align: center;">${author["sole-authors"].length} Sole-authored Papers:</strong></h6>`;
                            ul.appendChild(soleAuthorsHeader);
      
                            author["sole-authors"].forEach((item) => {
                                const li = document.createElement("li");
                                li.innerHTML = `-- <a href=${item.doi}" target="_blank" style="marginBottom:2px">Paper: ${item.paper}</a><br> <em> Author: ${item.authors}</em><p>`;
                                ul.appendChild(li);
                            });
                        } else {
                            const noSoleAuthors = document.createElement("li");
                            noSoleAuthors.textContent = "No Sole-Author papers found.";
                            ul.appendChild(noSoleAuthors);
                        }
      
                        listContainer.appendChild(ul);
                    } else {
                        const papers = await fetchPapersByYear(year);
                        if (papers.papers.length>0) {
                            listContainer.innerHTML = `<h6>Year: ${year} - ${papers.papers.length} Papers: </h6>`;
                            const ul = document.createElement("ul");
                            papers.papers.sort((a,b) => b.citation - a.citation);
                            papers.papers.forEach((paper) => {
                                const li = document.createElement("li");
                                const link = document.createElement("a");
                                link.href = paper.doi;
                                link.textContent = `Paper: ${paper.title}`;
                                link.target = "_blank";
                                link.rel = "noopener noreferrer";
                                const citation = document.createElement("em");
                                citation.textContent = ` citation: ${paper.citation}`;
                                citation.style.marginLeft = "10px";
                                li.appendChild(link);
                                li.appendChild(citation);
                                ul.appendChild(li);
                            });
                            listContainer.appendChild(ul);
                        } else {
                            listContainer.innerHTML += `<p>No papers found for year ${year}.</p>`;
                        }
                    }
                }
            }
          }
        },
      });
    }
    async function initialize3() {
      const maxYear = await fetchCurrentYear();
      startYearRange.max=maxYear;
      const StartYear = startYearRange.value;
      endYearRange.max=maxYear;
      endYearRange.value=maxYear;
      endYearText.innerText = maxYear;
      const EndYear = endYearRange.value;
      try {
        const response = await fetch(`/topics_papers/${StartYear}/${EndYear}/topics-papers`);
        const data = await response.json();
        if (data.error) {
          alert(data.error);
          return;
        }
        updateLineChart(StartYear, EndYear);
      } catch (error) {
        console.error("Error fetching data:", error);
        alert("Failed to fetch data. Please try again.");
      }
    } 

    // Forth part
    const yearRangeStart4 = document.getElementById('yearRangeStart4');
    const yearRangeEnd4 = document.getElementById('yearRangeEnd4');
    const selectedYearStartLabel4 = document.getElementById('selectedYearStart4');
    const selectedYearEndLabel4 = document.getElementById('selectedYearEnd4');
    const showNetworkButton = document.getElementById("showNetworkButton");
    const networkGraph = document.getElementById("networkGraph");
    const authorInfo = document.getElementById("authorInfo");
    yearRangeStart4.addEventListener("input", async() => {
      selectedYearStartLabel4.textContent = yearRangeStart4.value
      yearRangeEnd4.min = yearRangeStart4.value;
      if (parseInt(yearRangeEnd4.value) < parseInt(yearRangeStart4.value) || parseInt(selectedYearEndLabel4.textContent) < parseInt(selectedYearStartLabel4.textContent)) {
        yearRangeEnd4.value = yearRangeStart4.value;
        selectedYearEndLabel4.textContent = yearRangeStart4.value;
      }
    });
    yearRangeEnd4.addEventListener("input", async() => {
      if (parseInt(yearRangeEnd4.value) < parseInt(yearRangeStart4.value)) {
        yearRangeEnd4.value = yearRangeStart4.value;
        selectedYearEndLabel4.textContent = yearRangeStart4.value;
      }
      else {
        selectedYearEndLabel4.textContent = yearRangeEnd4.value;}
    });
    // Fetch network data and render the graph
    async function fetchAndRenderNetwork(startYear, endYear) {
      try {
        const response = await fetch(`${BASE_URL}/topics_papers/${startYear}/${endYear}/papers-authors-network`);
        const data = await response.json();
        if (!data || data.error || data.papers.length < 1 || data.graph.nodes.length < 1) {
          networkGraph.innerHTML = '<p class="grey-text">No papers or network data available.</p>';
          return;
        }

        networkData = data.graph;
        renderNetworkGraph(data.graph);
      } catch (error) {
        console.error("Error fetching network data:", error);
      }
    }
    // Network graph using D3.js
    function renderNetworkGraph(graph) {
      d3.select(networkGraph).selectAll("*").remove();
      const width = networkGraph.offsetWidth;
      const height = networkGraph.offsetHeight;
      console.log("number of nodes: ",graph.nodes.length,"。number of edges: ",graph.edges.length)
      const svg = d3.select(networkGraph)
          .append("svg")
          .attr("width", width)
          .attr("height", height);
      const zoomGroup = svg.append("g");
  
      const simulation = d3.forceSimulation(graph.nodes)
          .force("link", d3.forceLink(graph.edges).id(d => d.id).distance(30))
          .force("charge", d3.forceManyBody().strength(-65))
          .force("center", d3.forceCenter(width / 2, height / 2))
          .force("collide", d3.forceCollide(50));
      setTimeout(() => {
            simulation.stop();  
            console.log("Force simulation stopped after 60 seconds.");
      }, 60000);
      const tooltip = d3.select("#networkGraph")
          .append("div")
          .style("position", "absolute")
          .style("background", "rgba(249, 249, 249, 0.9)")
          .style("border", "1px solid #d3d3d3")
          .style("border-radius", "5px")
          .style("padding", "5px")
          .style("pointer-events", "none")
          .style("opacity", 0);
      const drag = d3.drag()
          .on("start", (event, d) => {
              if (!event.active) simulation.alphaTarget(0.3).restart(); 
              d.fx = d.x; 
              d.fy = d.y;
          })
          .on("drag", (event, d) => {
              d.fx = event.x; 
              d.fy = event.y;
          })
          .on("end", (event, d) => {
              if (!event.active) simulation.alphaTarget(0); 
              d.fx = null; 
              d.fy = null;
          });
      const colorScale = d3.scaleOrdinal(d3.schemeCategory10);
      const paperColorMap = new Map();
  
      graph.edges.forEach(edge => {
          if (!paperColorMap.has(edge.paper)) {
              paperColorMap.set(edge.paper, colorScale(paperColorMap.size));
          }
      });
      const edgeCount = new Map();
      graph.edges.forEach(edge => {
          const key = `${edge.source}-${edge.target}`;
          const reverseKey = `${edge.target}-${edge.source}`;
          if (edgeCount.has(key)) {
              edgeCount.get(key).push(edge);
          } else if (edgeCount.has(reverseKey)) {
              edgeCount.get(reverseKey).push(edge);
          } else {
              edgeCount.set(key, [edge]);
          }
      });
  
      edgeCount.forEach(edges => {
          if (edges.length > 1) {
              edges.forEach((edge, index) => {
                  edge.edgeIndex = index - (edges.length - 1) / 2; 
              });
          } else {
              edges[0].edgeIndex = 0; 
          }
      });
  
      const link = zoomGroup.append("g")
          .selectAll("path")
          .data(graph.edges)
          .enter()
          .append("path")
          .attr("fill", "none")
          .attr("stroke", d => paperColorMap.get(d.paper))
          .attr("stroke-width", 1.5)
          .on("mouseover", (event, d) => {
            tooltip
                .html(`<strong>Paper:</strong> ${d.paper}`)
                .style("left", `${event.pageX + 10}px`)
                .style("top", `${event.pageY + 10}px`)
                .style("opacity", 1);
          })
          .on("mousemove", (event) => {
            const [x, y] = d3.pointer(event, d3.select("#networkGraph").node());
            tooltip
                .style("left", `${x + 10}px`)
                .style("top", `${y + 10}px`);
          })
          .on("mouseout", () => {
              tooltip.style("opacity", 0);
          });
  
      const node = zoomGroup.append("g")
          .selectAll("circle")
          .data(graph.nodes)
          .enter()
          .append("circle")
          .attr("r", 10)
          .attr("fill", "#4285F4")
          .on("click", (event, d) => displayAuthorDetails(d.id))
          .on("mouseover", (event, d) => {
              tooltip
                  .html(`<strong>Author:</strong> ${d.id}`)
                  .style("left", `${event.pageX + 10}px`)
                  .style("top", `${event.pageY + 10}px`)
                  .style("opacity", 1);
          })
          .on("mousemove", (event) => {
            const [x, y] = d3.pointer(event, d3.select("#networkGraph").node());  
            tooltip
                  .style("left", `${x + 10}px`)
                  .style("top", `${y + 10}px`);
          })
          .on("mouseout", () => {
              tooltip.style("opacity", 0);
          });
  
      simulation.on("tick", () => {
        const extraMargin = graph.edges.length >= 700 ? 3000 :
                            graph.edges.length >= 600 ? 2000 :
                            graph.edges.length >= 500 ? 1600 :
                            graph.edges.length >= 400 ? 1000 :
                            graph.edges.length >= 300 ? 850 :
                            graph.edges.length >= 200 ? 600 :
                            graph.edges.length >= 100 ? 350 :
                            graph.edges.length >= 40 ? 100 :
                            -5;
          graph.nodes.forEach(d => {
              d.x = Math.max(-extraMargin, Math.min(width + extraMargin, d.x));
              d.y = Math.max(-extraMargin, Math.min(height + extraMargin, d.y));
          });
  
          link.attr("d", d => {
              const dx = d.target.x - d.source.x;
              const dy = d.target.y - d.source.y;
              const distance = Math.sqrt(dx * dx + dy * dy);
  
              if (d.edgeIndex !== 0) {
                  const offset = d.edgeIndex * 10; 
                  const angle = Math.atan2(dy, dx); 
                  const cx = (d.source.x + d.target.x) / 2 - offset * Math.sin(angle);
                  const cy = (d.source.y + d.target.y) / 2 + offset * Math.cos(angle);
  
                  return `M${d.source.x},${d.source.y} Q${cx},${cy} ${d.target.x},${d.target.y}`;
              } else {
                  return `M${d.source.x},${d.source.y}L${d.target.x},${d.target.y}`;
              }
          });
  
          node
              .attr("cx", d => d.x)
              .attr("cy", d => d.y);
      });
  
      const zoom = d3.zoom()
          .scaleExtent([0.5, 5])
          .on("zoom", event => {
              zoomGroup.attr("transform", event.transform);
          });
  
      svg.call(zoom);
      node.call(drag);
    }
    // Display author details
    async function displayAuthorDetails(author) {
      try {
        const response = await fetch(`${BASE_URL}/authors/${author}/papers-topics`);
        const data = await response.json();
        if (!data || data.error) {
          authorInfo.innerHTML = "<p>Author details not found.</p>";
          return;
        }
        const papersList = data.papers.map(paper => {
          const title = paper.title;
          const doi = paper.doi;
          return doi && doi !== "No DOI Available"
            ? `<li>-- <a href="${doi}" target="_blank">${title}</a></li>`
            : `<li>-- ${title}</li>`;
        }).join("");
        authorInfo.innerHTML = `
          <h6>${author}</h6>
          <!--<p><strong>Topics:</strong> ${data.topics.join(", ")}</p>-->
          <p><strong>Papers:</strong></p>
          <ul>${papersList}</ul>
        `;
      } catch (error) {
        console.error("Error fetching author details:", error);
      }
    }
    showNetworkButton.addEventListener("click", () => {
      authorInfo.innerHTML = `<p class="grey-text">Click on an author node to see their details.</p>`;
      const startYear = yearRangeStart4.value;
      const endYear= yearRangeEnd4.value;
      if (startYear && endYear) {
        fetchAndRenderNetwork(startYear,endYear);
      }
    });
    document.getElementById("fullscreenButton").addEventListener("click", () => {
      const graphContainer = document.getElementById("networkGraphContainer");
      if (!document.fullscreenElement) {
          if (graphContainer.requestFullscreen) {
              graphContainer.requestFullscreen();
          } else if (graphContainer.mozRequestFullScreen) { 
              graphContainer.mozRequestFullScreen();
          } else if (graphContainer.webkitRequestFullscreen) { 
              graphContainer.webkitRequestFullscreen();
          } else if (graphContainer.msRequestFullscreen) { 
              graphContainer.msRequestFullscreen();
          }
      } else {
          if (document.exitFullscreen) {
              document.exitFullscreen();
          } else if (document.mozCancelFullScreen) {
              document.mozCancelFullScreen();
          } else if (document.webkitExitFullscreen) {
              document.webkitExitFullscreen();
          } else if (document.msExitFullscreen) {
              document.msExitFullscreen();
          }
      }
    });
    document.addEventListener("fullscreenchange", () => {
      const graphContainer = document.getElementById("networkGraphContainer");
      const networkGraph = document.getElementById("networkGraph");
      if (document.fullscreenElement) {
          networkGraph.style.width = "100vw";
          networkGraph.style.height = "100vh";
          networkGraph.style.backgroundColor = "white"; 
          graphContainer.style.backgroundColor = "white";
      } else {
          networkGraph.style.width = "100%";
          networkGraph.style.height = "500px";
          networkGraph.style.backgroundColor = ""; 
          graphContainer.style.backgroundColor = "";
      }
  
      if (typeof renderNetworkGraph === "function" && window.networkData) {
          renderNetworkGraph(window.networkData);
      }
    });
    
    async function initialize4() {
      const currentYear4 = await fetchCurrentYear();
      yearRangeStart4.max = currentYear4;
      yearRangeEnd4.max = currentYear4;
      yearRangeStart4.value = currentYear4;
      yearRangeEnd4.value = currentYear4;
      selectedYearStartLabel4.innerText = currentYear4;
      selectedYearEndLabel4.innerText = currentYear4;
    }

    // Five part
    const lineChartCanvas5 = document.getElementById('lineChart5');
    const InfoList = document.getElementById('InfoList');
    const authorSearch = document.getElementById('authorSearch');
    let lineChart5;
    const autocompleteOptions = {};
    const autocompleteInstance = M.Autocomplete.init(authorSearch, {
      data: autocompleteOptions,
      onAutocomplete: async (selectedAuthor) => {
        if (selectedAuthor) {
          console.log("Selected Author:", selectedAuthor);
          await updateLineChart1(selectedAuthor); 
        }
      },
    });
    // Listen input 
    authorSearch.addEventListener('input', async () => {
      InfoList.innerHTML="";
      const query = authorSearch.value.trim();
      if (query.length === 0) {    
          autocompleteInstance.updateData({});
          return;
      }
      try {
          const response = await fetch(`${BASE_URL}/authors/search?query=${query}`);
          const data = await response.json();
          if (data.authors) {
              const autocompleteData = {};
              data.authors.forEach(author => {
                  autocompleteData[author] = null; 
              });
              autocompleteInstance.updateData(autocompleteData);
              autocompleteInstance.open(); 
          }
      } catch (error) {
          console.error("Error fetching authors:", error);
      }
    });
    // Update the line chart
    async function updateLineChart1(author) {
      try {
          const response = await fetch(`${BASE_URL}/authors/${author}/lineChart`);
          const data = await response.json();
          if (data.error) {
            alert(data.error);
            return;
          }
          const chartData = data.chartData;
          const years = chartData.map(item => item.year);
          const topicsCounts = chartData.map(item => item.topics);
          const papersCounts = chartData.map(item => item.papers);
          const papersCitation = chartData.map(item => item.citations);
          if (lineChart5) {
              lineChart5.destroy();
          }
          lineChart5 = new Chart(lineChartCanvas5, {
              type: "line",
              data: {
                  labels: years,
                  datasets: [
                      {
                          label: "Number of Topics",
                          data: topicsCounts,
                          borderColor: "rgba(54, 162, 235, 1)",
                          backgroundColor: "rgba(54, 162, 235, 0.2)",
                          borderWidth: 2,
                          fill: true,
                          //pointRadius: window.innerWidth <= 768 ? 8 : 3, 
                          pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
                      },
                      {
                          label: "Number of Papers",
                          data: papersCounts,
                          borderColor: "rgba(255, 99, 132, 1)",
                          backgroundColor: "rgba(255, 99, 132, 0.2)",
                          borderWidth: 2,
                          fill: true,
                          //pointRadius: window.innerWidth <= 768 ? 8 : 3,  
                          pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
                      },
                      {
                        label: "Numbar of times cited",
                        data: papersCitation,
                        borderColor: "rgba(75, 192, 192, 1)",
                        backgroundColor: "rgba(75, 192, 192, 0.2)",
                        borderWidth: 2,
                        fill: true,
                        //pointRadius: window.innerWidth <= 768 ? 8 : 3,  
                        pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
                    },
                  ],
              },
              options: {
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: {
                      legend: {
                          display: true,
                          position: "top",
                      },
                      tooltip: {
                        callbacks: {
                            label: function (tooltipItem) {
                                const datasetIndex = tooltipItem.datasetIndex;
                                const value = tooltipItem.raw;
                                const year = tooltipItem.label;
                                if (datasetIndex === 2) {
                                    return `Cited ${value} times`; 
                                }
                                if (datasetIndex === 0) {
                                  return `Papers in ${year} covering ${value} topics`; 
                                }
                            }
                        }
                      }
                  },
                  scales: {
                      x: {
                          title: {
                              display: true,
                              text: "Year",
                          },
                      },
                      y: {
                          title: {
                              display: true,
                              text: "Count",
                          },
                          beginAtZero: true,
                      },
                  },
                  onClick: async (event) => {
                    InfoList.innerHTML = "";
                    const points = lineChart5.getElementsAtEventForMode(
                        event,
                        'nearest',
                        { intersect: true },
                        false
                    );
                    if (!points.length) {
                      console.warn("No data point clicked");
                      return; 
                    }
                    const year = years[points[0].index];
                    const data = await fetchAuthorInfo(author, year);
                    if (!data) return;
                    if (points.length === 1) {
                        const isTopic = points[0].datasetIndex === 0;
                        updateList(author, year, isTopic, 1, data);
                    } else {
                        const isTopic = points[0].datasetIndex === 0;
                        updateList(author, year, isTopic, 2, data);
                    }
                  },
              },
          });
      } catch (error) {
          console.error("Error updating line chart:", error);
          alert("Failed to fetch chart data. Please try again.");
      }
    }
    async function fetchAuthorInfo(author, year) {
      try {
          const response = await fetch(`${BASE_URL}/authors/${author}/${year}/topics-papers`);
          const data = await response.json();
  
          if (data.error) {
              alert(data.error);
              return null;
          }
          return data;
      } catch (error) {
          console.error("Error fetching author info:", error);
          alert("Failed to fetch data. Please try again.");
          return null;
      }
    }
    // Update a list element with data
    async function updateList(author, year, isTopic, num, data) {
      const sectionId = `Topics-Papers-${year}`;
      let section = document.getElementById(sectionId);

      if (!section) {
          section = document.createElement("div");
          section.id = sectionId;

          const titleElement = document.createElement("li");
          titleElement.className = "collection-header";
          titleElement.innerHTML = `<h6 class="center-align">${author} - Year: ${year} </h6>`;
          section.appendChild(titleElement);

          InfoList.appendChild(section);
      } else {
          section.innerHTML = "";
      }
      if (num===1){
        if (isTopic) {
          const topicHeader = document.createElement("li");
          topicHeader.className = "collection-subheader";
          topicHeader.innerHTML = `<p><strong>Topics: </strong></p>`;
          section.appendChild(topicHeader);

          data.topics.forEach(topic => {
              const li = document.createElement("li");
              li.className = "collection-item";
              li.textContent = `-- ${topic}`;
              section.appendChild(li);
          });
        }
        else{
          const paperHeader = document.createElement("li");
          paperHeader.className = "collection-subheader";
          paperHeader.innerHTML = `<p><strong>Papers: </strong></p>`;
          section.appendChild(paperHeader);
          data.papers.sort((a, b) => b.citation - a.citation);
          data.papers.forEach(item => {
              const li = document.createElement("li");
              li.className = "collection-item";

              const title = item.title || "No Title";
              const citation = item.citation;
              const titleLink = item.doi ? `<a href="${item.doi}" target="_blank">Paper: ${title}</a>` : title;
              li.innerHTML = `-- <em>Cited ${citation} times </em><strong>${titleLink}</strong> `;
              section.appendChild(li);
          });
        }
      }
      else{
          const topicHeader = document.createElement("li");
          topicHeader.className = "collection-subheader";
          topicHeader.innerHTML = `<p><strong>Topics: </strong></p>`;
          section.appendChild(topicHeader);
          data.topics.forEach(topic => {
              const li = document.createElement("li");
              li.className = "collection-item";
              li.textContent = `-- ${topic}`;
              section.appendChild(li);
          });

          const paperHeader = document.createElement("li");
          paperHeader.className = "collection-subheader";
          paperHeader.innerHTML = `<p><strong>Papers: </strong></p>`;
          section.appendChild(paperHeader);
          data.papers.sort((a, b) => b.citation - a.citation);
          data.papers.forEach(item => {
              const li = document.createElement("li");
              li.className = "collection-item";
              const title = item.title || "No Title";
              const citation = item.citation;
              const titleLink = item.doi ? `<a href="${item.doi}" target="_blank">Paper: ${title}</a>` : title;
              li.innerHTML = `-- <em>Cited ${citation} times</em> <strong>${titleLink}</strong> `;
              section.appendChild(li);
          });
      }
      

      InfoList.appendChild(section);
    }

    initialize1();
    initialize2();
    initialize3();
    initialize4();
    window.addEventListener("resize", () => {
      const selectedAuthor = authorSearch.value.trim();
      updateTagCloud1(yearRangeStart1.value, yearRangeEnd1.value);
      updateTagCloud2(yearRangeStart2.value, yearRangeEnd2.value);
      updateLineChart(parseInt(startYearRange.value),parseInt(endYearRange.value))
      if (selectedAuthor) {
          updateLineChart1(selectedAuthor);
      }
    });
    window.addEventListener("scroll", () => {
      d3.selectAll(".tag-tooltip-1, .tag-tooltip-2").style("display", "none");
    });
});