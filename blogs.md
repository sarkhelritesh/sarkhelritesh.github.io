---
title: Blogs
permalink: /blogs/
---
Articles by [Jantram](https://jantram.github.io) researchers that I have shared on [LinkedIn]({{ site.author.linkedin }}), grouped by the month I shared them.
{% for m in site.data.blogs %}
<h2>{{ m.month }}</h2>
<ul>
{%- for p in m.posts %}
  <li><a href="{{ p.url }}">{{ p.title }}</a><br><span class="muted">{{ p.author }}</span></li>
{%- endfor %}
</ul>
{% endfor %}
