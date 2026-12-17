---
title: People Pages and Research Areas
layout: documentation_page
permalink: /doc/people/
nav_parent: Info
doc_page: true
nav_weight: 102
---

# People pages and research areas

---

## Structure of people pages

### One person - one file

Each person's page corresponds to a single file in the `_departmentpeople/` folder called `[UVA_COMPUTING_ID].md` (all these files are here on [GitHub](https://github.com/uva-math/uva-math-code/tree/master/_departmentpeople)). This naming is for the purposes of consistency with links in the old website. This file corresponds to the page `{{site.url}}/people/[UVA_COMPUTING_ID]/`. The people listings such as [{{site.url}}/faculty/]({{site.url}}/faculty/) and listings by research areas are generated automatically.

**Note.** The subfolders in `_departmentpeople/` are purely for convenience - they do not affect anything in the actual website.

Here's an example of such a file for a particular faculty member. The page itself is at [{{site.url}}/people/lap5r/]({{site.url}}/people/lap5r/).

{% highlight markdown linenos %}
---
UVA_id: lap5r
lastname: Petrov
name: Leonid
pronouns: he/him
general_position: faculty
position: Professor
office: 209 Kerchof Hall
phone: 434-924-4167
email: petrov@virginia.edu
image: __SITE_URL__/img/people/2023-fall/Leonid.jpg
personal_page: http://lpetrov.cc/

research_tags:
- PR
- CO

specialty: Integrable Probability, Algebraic Combinatorics
---


## Selected Publications
- Cyclic extensions and the local lifting problem (with S. Wewers), Ann. of Math. **180**, No. 1 (2014), 233--284.
- Fields of moduli of three-point $G$-covers with cyclic $p$-Sylow, I, Algebra Number Theory **6**, No. 5 (2012), 833--883.
{% endhighlight %}

### Referencing a person on the website by UVA computing ID

Having all data on people in one place allows to quickly reference them by
UVA computing ID. For example, the code
`{% raw %}{% include person_info.html UVA_id="lap5r" %}{% endraw %}`
produces the following nice listing of information about a
faculty member with computing ID `lap5r`:

{% include person_info.html UVA_id="lap5r" %}

This is powered by [this include file](https://github.com/uva-math/uva-math-code/blob/master/_includes/person_info.html) on GitHub, and one can create similar files to get, for example, reference without office number. All links are also taken from the person's data and are handled correctly in case, say, personal page or phone is missing:&nbsp; {% include person_info.html UVA_id="hcg3m" %}

If there is no such computing ID (e.g. if a person left), then one space is displayed: {% include person_info.html UVA_id="no_such_id" %}. (Code: `{% raw %}{% include person_info.html UVA_id="no_such_id" %}{% endraw %}`)

### Fields in the people pages

#### Content

The first 15 lines in this file are for configuration, separated by two `---`. The lines after line 15 (after the second `---`) can be any content the person would like on their page, such as
- Selected publications
- More detailed description of research interests
- Any links, pictures, and so on

The syntax is [markdown](https://github.com/adam-p/markdown-here/wiki/Markdown-Cheatsheet). Math formulas are also [supported]({{site.url}}/doc/math/).
As usual, plain HTML is supported inside markdown.

#### Configuration

Most configuration fields are self-evident, except the following:

<span class="nonupper-h5">general\_position</span>

This field is used to put the person in a correct listing such as [{{site.url}}/postdocs/]({{site.url}}/postdocs/) or [{{site.url}}/gradstudents/]({{site.url}}/gradstudents/). Possible values are:

- `emeritus`
- `faculty` (tenure-track or tenured)
- `gradstudent`
- `lecturer`
- `postdoc`
- `recent-postdoc` (postdocs who recently finished; they appear only under "Recent Postdoctoral Scholars" on [{{site.url}}/postdocs/]({{site.url}}/postdocs/), and are left out of the alphabetical [directory]({{site.url}}/directory/))
- `staff`

This field is also used in automatically counting the number of faculty/postdocs/etc on pages like [about]({{site.url}}/about/).

The exact title of the position is under `position:` configuration field, as in `position: Assistant Professor`.

<span class="nonupper-h5">years</span>

Optional. Give the years the person held the position, as in `years: 2023-2026`. When present, it is printed after the position title, both in listings and on the person's own page. It is meant for people who have left, such as `recent-postdoc`; leave it out for current members.

<span class="nonupper-h5">image</span>

Put the image file (`jpg` or `png`, any size/dimensions, but square and up to `600x600` preferred) into the folder `/img/people/` in the source code, and link it in a configuration field like `image: __SITE_URL__/img/people/Obus.jpg`.

**Important!** keep the `__SITE_URL__` prefix as is, this is needed for correct automatic generation of the website.

<span class="nonupper-h5">office_hours</span>

If you'd like, you can add office hours to be displayed on the website.
They will be shown in the list of people and on the person's page at the department website.
However, this information should be kept up to date, and so office
hours should probably not be added for all facutly.

<span class="nonupper-h5">field\_of\_interest</span>

Optional. One short field, as in the graduate program brochure, for example `field_of_interest: Algebraic Topology`.
It is listed on the [research areas page]({{site.url}}/facultyresearch/) and on the cards of the research area pages.
When there is no `specialty`, it is also shown as the research interests on the person's page and in the lists of people.

<span class="nonupper-h5">research\_tags</span>

This is a field which determines how people are displayed by research area
in the general lists of the people in the department (for example, [Analysis research group]({{site.url}}/research/APDE/)).
See [below](#research_areas_pages) for details.

### Adding/removing people

To *add a person*, make a new file and fill all the fields in. The person's page will appear on the website on correct pages.

To *remove a person*, either delete the file, or remove it from the building of the website by adding `published: false`, say, before the `research_tags:` line.

To unpublish a person's page, set `published: false` in their file, or move the file to the `/_UNPUBLISHED/` directory.

---

## <a name="research_areas_pages">Research areas</a>

### Adding research areas to people

The listings of people by research area such as [{{site.url}}/research/APDE/]({{site.url}}/research/APDE/) are generated automatically from the tags in each person's configuration, as in the example above:

{% highlight html %}
research_tags:
- PR
- CO
{% endhighlight %}

Here are the possible tags:

<ul>
{% for tag in site.data.research_tags %}{% unless tag.overtag %}
<li><code class="highlighter-rouge">{{tag.tag}}</code> {{tag.name}}</li>
{% endunless %}{% endfor %}
</ul>

The tags are defined in the file `_data/research_tags.yml` ([GitHub link](https://github.com/uva-math/uva-math-code/blob/master/_data/research_tags.yml)). An entry with `overtag: true` is a group: it lists everyone who has one of the tags under its `includes`.

### Changing global research areas

For correct display of research areas, two conditions must be met:

1. The tag or group is described in `_data/research_tags.yml` as above
2. A simple file with permalink corresponding to its `tag` must be manually created. These files are in `people/research/` folder, see an [example file on GitHub](https://github.com/uva-math/uva-math-code/blob/master/people/research/analysis.md).
