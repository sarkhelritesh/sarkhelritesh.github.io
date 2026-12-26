---
title: Blogs
description: "Articles on AI agents by researchers at Jantram, the research group directed by Ritesh Sarkhel at IIT Kharagpur."
permalink: /blogs/
---
Articles by [Jantram](https://jantram.github.io) researchers that I have shared on [LinkedIn]({{ site.author.linkedin }}).
{% for m in site.data.blogs %}
<h2>{{ m.month }}</h2>
<ul>
{%- for p in m.posts %}
  <li><a href="{{ p.url }}">{{ p.title }}</a><br><span class="muted">{{ p.author }}</span></li>
{%- endfor %}
</ul>
{% endfor %}
