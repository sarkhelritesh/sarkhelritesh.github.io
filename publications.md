---
title: Selected publications
description: "Selected publications by Ritesh Sarkhel on agentic AI, large language models and information extraction, at ICLR, EMNLP, NeurIPS, SIGDIAL and VLDB."
permalink: /publications/
---
For a more complete list, see my [Google Scholar profile]({{ site.author.scholar }}).
{% assign years = site.data.publications | group_by: "year" %}
<div class="years pubs">
{%- for y in years %}
  <section aria-labelledby="y{{ y.name }}">
    <h2 id="y{{ y.name }}">{{ y.name }}</h2>
    <ul>
    {%- for p in y.items %}
      {%- assign link = p.url | default: p.pdf %}
      <li>
        <strong class="short">{{ p.short }}</strong>
        <div>
          {% if link %}<a class="title" href="{{ link | relative_url | escape }}">{{ p.title }}</a>{% else %}<span class="title">{{ p.title }}</span>{% endif %}
          {%- if p.authors %}
          <p>{{ p.authors | replace: ". ", ".&nbsp;" | replace: "R.&nbsp;Sarkhel", "<strong>R.&nbsp;Sarkhel</strong>" }}</p>
          {%- endif %}
          <p class="muted venue">{{ p.venue }}{% if p.details %}, {{ p.details }}{% endif %}</p>
          {%- if p.pdf or p.slides %}
          <div class="more">{% if p.pdf %}<a href="{{ p.pdf | relative_url }}" aria-label="PDF: {{ p.title | escape }}">PDF</a>{% endif %}{% if p.slides %}<a href="{{ p.slides | relative_url }}" aria-label="Slides: {{ p.title | escape }}">Slides</a>{% endif %}</div>
          {%- endif %}
          {%- if p.summary %}
          <details><summary>Summary</summary><p>{{ p.summary }}</p></details>
          {%- endif %}
        </div>
      </li>
    {%- endfor %}
    </ul>
  </section>
{%- endfor %}
</div>
