document.addEventListener('DOMContentLoaded', () => {
    const urlParams = new URLSearchParams(window.location.search);
    const topic = urlParams.get("topic"); 
    const BASE_URL = `${window.location.protocol}//${window.location.hostname}:443`;//https://minipc1.informatik.tu-chemnitz.de
    //Nav
    const elems = document.querySelectorAll('.sidenav');
    M.Sidenav.init(elems);

    const modals = document.querySelectorAll('.modal');
    M.Modal.init(modals);
    
    if (topic) {
        document.getElementById("topicDisplay").textContent = `Selected Topic: ${topic}`;
    } else {
        document.getElementById("topicDisplay").textContent = "No topic selected.";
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
    async function fetchPapers(year,topic) {
        try {
            const response = await fetch(`${BASE_URL}/match_t_p/${year}/${topic}/papers`);
            return await response.json();
        } catch (error) {
            console.error("Error fetching papers:", error);
            return { papers: [] };
        }
    }
    //First part
    async function fetchTimelineData(topic) {
      try {
          const response_year = await fetch(`${BASE_URL}/topics_papers/${topic}/chart_info`);
          const data = await response_year.json();
          const response_papers = await fetch(`${BASE_URL}/match_t_p/${topic}/linechart`);
          const papersData = await response_papers.json();
          const sortedData = data.data.sort((a, b) => a.year - b.year);
          const years = sortedData.map(entry => Math.trunc(entry.year));
          const exists = sortedData.map(entry => entry.exists);
          const source = sortedData.map(entry => entry.topic_source);
          const pointDataset = {
            label: `Presence of "${topic}"`,
            data: years.map((year, index) => ({
                x: Math.trunc(year),
                y: 1  
            })),
            pointBackgroundColor: exists.map(exist => exist === 1 ? 'rgba(63, 81, 181, 1)' : 'rgba(169, 169, 169, 1)'),
            pointBorderColor: exists.map(exist => exist === 1 ? 'rgba(63, 81, 181, 1)' : 'rgba(169, 169, 169, 1)'),
            pointRadius: 8,
            //pointHoverRadius: 10,
            showLine: false
          };
          
          const lineDataset = {
              label: `Line Connection`,
              data: years.map((year, index) => ({
                  x: year,
                  y: 1  
              })),
              borderColor: 'rgba(63, 81, 181, 0.7)',
              borderWidth: 2,
              showLine: true,
              pointRadius: 0,
              lineTension: 0
          };
          
          const ctx = document.getElementById("timelineChart").getContext("2d");
          new Chart(ctx, {
              type: 'line',
              data: { datasets: [pointDataset, lineDataset] },
              options: {
                  responsive: true,
                  scales: {
                      x: {
                          type: 'linear',
                          position: 'bottom',
                          ticks: {
                              autoSkip: false, 
                              callback: value => Math.round(value), 
                              
                              maxRotation: 0, 
                              minRotation: 0, 
                              padding: 10,
                          },
                          grid: { display: false }
                      },
                      y: {
                          ticks: {display: false, },
                          display: false,
                          grid: { display: false }
                      }
                  },
                  plugins: {
                      legend: { display: false },
                      tooltip: {
                        enabled: true,  
                        callbacks: {
                              title: () => '',
                              label: tooltipItem => {
                                  const year = Math.trunc(tooltipItem.raw.x);
                                  const topicSource = source[tooltipItem.dataIndex];  
                                  let sourceText = "Source:";
                                  if (topicSource === "program") {
                                      sourceText = "Source: program";
                                  } else if (topicSource === "cfp") {
                                      sourceText = "Source: cfp";
                                  } else if (topicSource === "cfp and program") {
                                      sourceText = "Source: cfp and program";
                                  }
                                  const publications = papersData.data.find(entry => entry.year === year)?.papers || 0;  
                                  return `Year: ${year} ${sourceText} Publications: ${publications}`;
                                  //return `Year: ${year}, Source: ${source[tooltipItem.dataIndex]}`;
                              }
                          }
                      }
                  }
              }
          });
      } catch (error) {
          console.error("Error fetching timeline data:", error);
      }
    }
    fetchTimelineData(topic);
    
    // second part
    let lineChart;
    const lineChartCanvas = document.getElementById("lineChart").getContext("2d");
    async function updateLineChart(topic) { 
        const response = await fetch(`${BASE_URL}/match_t_p/${topic}/linechart`);
        const data = await response.json();
        const years = data.data.map(entry => entry.year);
        const papersCounts = data.data.map(entry => entry.papers);
        const citationsCounts = data.data.map(entry => entry.citations);
        const authorCounts = data.data.map(entry => entry.authors);
        const authorPapers = data.data.map(entry => entry.author_paper);
        
        if (lineChart) {
            lineChart.destroy(); 
        }
        lineChart = new Chart(lineChartCanvas, {
            type: "line",
            data: {
                labels: years,
                datasets: [
                    {
                        label: "Number of Papers",
                        data: papersCounts,
                        borderColor: "rgba(54, 162, 235, 1)",
                        backgroundColor: "rgba(54, 162, 235, 0.2)",
                        borderWidth: 2,
                        fill: true,
                        pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
                    },
                    {
                        label: "Number of times cited",
                        data: citationsCounts,
                        borderColor: "rgba(255, 99, 132, 1)",
                        backgroundColor: "rgba(255, 99, 132, 0.2)",
                        borderWidth: 2,
                        fill: true,
                        pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
                    },
                    {
                        label: "Number of Authors",
                        data: authorCounts,
                        borderColor: "rgba(75, 192, 192, 1)",
                        backgroundColor: "rgba(75, 192, 192, 0.2)",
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
            
                                if (datasetIndex === 1) {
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
                    const listContainer = document.getElementById("paperList");
                    listContainer.innerHTML = ""; 
                    const points = lineChart.getElementsAtEventForMode(
                        event,
                        'nearest',
                        { intersect: true },
                        false
                    );
            
                    if (points.length === 0) return;
                    for (const point of points) {
                        const index = point.index;
                        const year = years[index];
                        const isPapers = point.datasetIndex === 0; 
                        const isAuthor = point.datasetIndex === 2;
                        const papers = await fetchPapers(year,topic);
                        if (isPapers) {
                            
                            if (papers.papers.length > 0) {
                                listContainer.innerHTML = `<h6>${year} - ${papers.papers.length} Papers: </h6>`;
                                const ul = document.createElement("ul");
                                papers.papers.sort((a, b) => b.citation - a.citation);
                                papers.papers.forEach((paper) => {
                                    const li = document.createElement("li");
                                    const link = document.createElement("a");
                                    li.innerHTML = `
                                        <strong>-- </strong>
                                        <em>Cited ${paper.citation} times</em>
                                    `;
                                    link.href = paper.doi;
                                    link.textContent = `Paper: ${paper.title}`;
                                    link.target = "_blank";
                                    link.rel = "noopener noreferrer";
                                    li.appendChild(link);
                                    ul.appendChild(li);
                                });
                                listContainer.appendChild(ul);
                            } else {
                                listContainer.innerHTML += `<p>No papers found for year ${year}.</p>`;
                            }
                        } else if (isAuthor){
                            const papersWithAuthors = authorPapers[index]; 
                            if (papersWithAuthors.length > 0) {
                                listContainer.innerHTML = `<h6>${year} - Papers & Authors:</h6>`;
                                const ul = document.createElement("ul");
                                papersWithAuthors.forEach((entry) => {
                                    const li = document.createElement("li");
                                    li.innerHTML = `-- <a href="${entry.doi}" target="_blank" rel="noopener noreferrer">Paper: ${entry.paper}</a> <br>Authors: ${entry.authors}<p>`;
                                    ul.appendChild(li);
                                });
                                listContainer.appendChild(ul);
                            }
                        }
                        else {
                            if (papers.papers.length > 0) {
                                listContainer.innerHTML = `<h6>${year} - ${papers.papers.length} Papers: </h6>`;
                                const ul = document.createElement("ul");
                                papers.papers.sort((a, b) => b.citation - a.citation);
                                papers.papers.forEach((paper) => {
                                    const li = document.createElement("li");
                                    const link = document.createElement("a");
                                    li.innerHTML = `
                                        <strong>-- </strong>
                                        <em>Cited ${paper.citation} times</em>
                                    `;
                                    link.href = paper.doi;
                                    link.textContent = `Paper: ${paper.title}`;
                                    link.target = "_blank";
                                    link.rel = "noopener noreferrer";
                                    li.appendChild(link);
                                    ul.appendChild(li);
                                });
                                listContainer.appendChild(ul);
                            } else {
                                listContainer.innerHTML += `<p>No papers found for year ${year}.</p>`;
                            }
                            //listContainer.innerHTML += `<p>Citations in ${year}: ${citationsCounts[index]}</p>`;
                        }
                    }
                }
            },
        });
    }
    updateLineChart(topic);
    //third part
    const yearRangeStart3 = document.getElementById('yearRangeStart3');
    const yearRangeEnd3 = document.getElementById('yearRangeEnd3');
    const selectedYearStartLabel3 = document.getElementById('selectedYearStart3');
    const selectedYearEndLabel3 = document.getElementById('selectedYearEnd3');
    const showNetworkButton = document.getElementById("showNetworkButton");
    const networkGraph = document.getElementById("networkGraph");
    const authorInfo = document.getElementById("authorInfo");
    yearRangeStart3.addEventListener("input", () => {
      selectedYearStartLabel3.textContent = yearRangeStart3.value
      yearRangeEnd3.min = yearRangeStart3.value;
      if (parseInt(yearRangeEnd3.value) < parseInt(yearRangeStart3.value) || parseInt(selectedYearEndLabel3.textContent) < parseInt(selectedYearStartLabel3.textContent)) {
        yearRangeEnd3.value = yearRangeStart3.value;
        selectedYearEndLabel3.textContent = yearRangeStart3.value;
      }
    });
    yearRangeEnd3.addEventListener("input", () => {
      if (parseInt(yearRangeEnd3.value) < parseInt(yearRangeStart3.value)) {
        yearRangeEnd3.value = yearRangeStart3.value;
        selectedYearEndLabel3.textContent = yearRangeStart3.value;
      }
      else {
        selectedYearEndLabel3.textContent = yearRangeEnd3.value;}
    });

    // Fetch network data and render the graph
    async function fetchAndRenderNetwork(startYear, endYear, topic) {
      try {
        const response = await fetch(`${BASE_URL}/authors/${startYear}/${endYear}/${topic}/papers-authors-network`);
        const data = await response.json();
        if (!data || data.error) {
          networkGraph.innerHTML = '<p class="grey-text">No papers or network data available.</p>';
          return;
        }
        networkData = data.graph;
        renderNetworkGraph(data.graph);
      } catch (error) {
        console.error("Error fetching network data:", error);
      }
    }
    // Render the network graph using D3.js
    function renderNetworkGraph(graph) {
      d3.select(networkGraph).selectAll("*").remove();
      const width = networkGraph.offsetWidth;
      const height = networkGraph.offsetHeight;
      const svg = d3.select(networkGraph)
          .append("svg")
          .attr("width", width*2)
          .attr("height", height*2);
      const zoomGroup = svg.append("g");
      const simulation = d3.forceSimulation(graph.nodes)
          .force("link", d3.forceLink(graph.edges).id(d => d.id).distance(30))
          .force("charge", d3.forceManyBody().strength(-65))
          .force("center", d3.forceCenter(width / 2, height / 2))
          .force("collide", d3.forceCollide(50));
  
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
          .on("click", (event, d) => displayAuthorDetails(d.id, graph))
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
          const extraMargin = graph.edges.length >= 40 ? 100 : -5;
          graph.nodes.forEach(d => {
              d.x = Math.max(-extraMargin, Math.min(width +extraMargin, d.x));
              d.y = Math.max(-extraMargin, Math.min(height +extraMargin, d.y));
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
    async function displayAuthorDetails(author,graph) {
      if (!graph || !graph.edges) {
        console.error("Graph data not available.");
        return;
      }  
      const relatedPapers = new Map(); 
      graph.edges.forEach(edge => {
          if (edge.source.id === author || edge.target.id === author) {
              relatedPapers.set(edge.paper,edge.paper_doi);
          }
      });
      const papersList = Array.from(relatedPapers)
          .map(([title, doi]) => `<li>-- <a href="${doi}" target="_blank">${title}</a></li>`)//<li>-- ${paper}</li>
          .join("");
      authorInfo.innerHTML = `
          <h6>${author}</h6>
          <p><strong>Papers:</strong></p>
          <ul>${papersList || "<li>No papers found.</li>"}</ul>
      `;
    }
    showNetworkButton.addEventListener("click", () => {
      authorInfo.innerHTML = `<p class="grey-text">Click on an author node to see their details.</p>`;
      const startYear = yearRangeStart3.value;
      const endYear= yearRangeEnd3.value;
      if (startYear && endYear && topic) {
        fetchAndRenderNetwork(startYear,endYear, topic);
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
      const currentYear3 = await fetchCurrentYear();
      yearRangeStart3.max = currentYear3;
      yearRangeEnd3.max = currentYear3;
      yearRangeStart3.value = 2015;
      yearRangeEnd3.value = currentYear3;
      selectedYearStartLabel3.innerText = 2015;
      selectedYearEndLabel3.innerText = currentYear3;
    }
    initialize4();
    //fourth part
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
          await updateLineChart1(selectedAuthor,topic); 
        }
      },
    });
    // Listen input 
    authorSearch.addEventListener('input', async () => {
      const query = authorSearch.value.trim();
      if (query.length === 0) {    
          autocompleteInstance.updateData({});
          return;
      }
      try {
          const response = await fetch(`${BASE_URL}/authors/${topic}/search?query=${query}`);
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
    async function updateLineChart1(author,topic) {
      try {
          const response = await fetch(`${BASE_URL}/authors/${author}/${topic}/lineChart`);
          const data = await response.json();
          if (data.error) {
            alert(data.error);
            return;
          }
          const chartData = data.chartData;
          const years = chartData.map(item => item.year);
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
                          label: "Number of Papers",
                          data: papersCounts,
                          borderColor: "rgba(54, 162, 235, 1)",
                          backgroundColor: "rgba(54, 162, 235, 0.2)",
                          borderWidth: 2,
                          fill: true,
                          pointHitRadius: window.innerWidth <= 768 ? 12 : 5,
                      },
                      {
                        label: "Number of times cited",
                        data: papersCitation,
                        borderColor: "rgba(255, 99, 132, 1)",
                        backgroundColor: "rgba(255, 99, 132, 0.2)",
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
            
                                if (datasetIndex === 1) {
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
                      const data = await fetchAuthorInfo(author, topic,year);
                      if (!data) return;
                      updateList(author, year, data);
                  },
              },
          });
      } catch (error) {
          console.error("Error updating line chart:", error);
          alert("Failed to fetch chart data. Please try again.");
      }
    }
    async function fetchAuthorInfo(author, topic,year) {
      try {
          const response = await fetch(`${BASE_URL}/authors/${author}/${topic}/lineChart`);
          const data = await response.json();
  
          if (data.error) {
              alert(data.error);
              return null;
          }
          const chartEntry = data.chartData.find(entry => entry.year === year);
          return chartEntry ? (chartEntry.papersInfo || "No paper! ") : "No paper! ";
      } catch (error) {
          console.error("Error fetching author info:", error);
          alert("Failed to fetch data. Please try again.");
          return null;
      }
    }
    async function updateList(author, year, data) {
      const sectionId = `Papers-${year}`;
      let section = document.getElementById(sectionId);

      if (!section) {
          section = document.createElement("div");
          section.id = sectionId;

          const titleElement = document.createElement("li");
          titleElement.className = "collection-header";
          titleElement.innerHTML = `<h6 class="center-align">${author} - Year: ${year} - Papers</h6>`;
          section.appendChild(titleElement);

          InfoList.appendChild(section);
      } else {
          section.innerHTML = "";
      }
      const paperHeader = document.createElement("li");
      paperHeader.className = "collection-subheader";
      paperHeader.innerHTML = `<p><strong>Papers: </strong></p>`;
      section.appendChild(paperHeader);

      if (data && Array.isArray(data) && data.length > 0) {
        data.sort((a, b) => b.citation - a.citation);
        data.forEach(item => {
            const li = document.createElement("li");
            li.className = "collection-item";

            const title = item.title || "No Title";
            const citation = item.citation;
            const titleLink = item.doi ? `<a href="${item.doi}" target="_blank">Paper: ${title}</a>` : title;

            li.innerHTML = `-- <em>Cited ${citation} times </em><strong>${titleLink}</strong> `;
            section.appendChild(li);
        });
      } else {
          const li = document.createElement("li");
          li.className = "collection-item";
          li.innerHTML = "No papers found for this year.";
          section.appendChild(li);
      }
      InfoList.appendChild(section);
    }
    window.addEventListener("resize", () => {
        const selectedAuthor = authorSearch.value.trim(); 
        updateLineChart(topic)
        if (selectedAuthor) {
            updateLineChart1(selectedAuthor, topic);
        }
    });
});