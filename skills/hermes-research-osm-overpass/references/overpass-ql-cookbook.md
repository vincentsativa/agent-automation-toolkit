# Overpass QL cookbook

Every block below runs as-is through `scripts/overpass.py -q '...'`.
Replace `BBOX` with `south,west,north,east` (e.g. `40.70,-74.02,40.75,-73.97`).
`AREA` forms use a place name instead of a box, which is better for whole
cities and avoids bbox edge artefacts.

## 1. Count every cafe in a box (cheapest possible question)

```
[out:json][timeout:120];
nwr["amenity"="cafe"](BBOX);
out count;
```

## 2. Competitors of one category, named, with contact tags

```
[out:json][timeout:120];
nwr["amenity"="dentist"]["name"](BBOX);
out center tags 200;
```

## 3. Brand density, how many stores of a brand exist in a city area

```
[out:json][timeout:180];
area["wikidata"="Q597"]->.city;
nwr["brand"="Starbucks"](area.city);
out center tags 300;
```

Use the place's Wikidata id (Q597 = Lisbon), never just the name. Measured
today: `name=Lisbon` returned 0 Starbucks, `name=Lisboa` returned 15 (wrong
area), `wikidata=Q597` returned 10 (the real city), name matching picks
whichever same-named place it finds first.

## 4. Everything within a radius of one address (a real competitor ring)

```
[out:json][timeout:120];
nwr(around:1609.34,40.7411,-73.9897)["shop"];
out center tags 200;
```
`around:` takes metres, then lat, lon. 1609.34 m = 1 mile.

## 5. Category gap analysis, what business categories exist in the area

```
[out:json][timeout:180];
nwr["shop"](BBOX);
out tags 2000;
```
Then count `tags.shop` values in the CSV. Keep `--limit` under a few thousand
or the mirror will time out.

## 6. Verify a client's OSM record (name, address, phone, website, hours)

```
[out:json][timeout:120];
nwr["name"~"Acme Dental",i]["addr:street"](BBOX);
out center tags;
```
`~"text",i` is a case-insensitive regex. Compare every returned tag against the
client's Google Business Profile, `phone`, `website`, `opening_hours` and
`addr:*` are the fields that surface in map results.

## 7. Restaurants with a website but no opening hours (a pitch list)

```
[out:json][timeout:180];
nwr["amenity"="restaurant"]["website"][!opening_hours](BBOX);
out center tags 300;
```
`[!key]` means "does not have". `[key]` means "has".

## 8. Office / co-working space supply in a city

```
[out:json][timeout:180];
nwr["office"](BBOX);
out center tags 500;
```

## 9. Chain vs independent split for one category

```
[out:json][timeout:180];
nwr["amenity"="cafe"]["brand"](BBOX);
out center tags 300;
```
The count of these rows is the chain side; total count from query 1 minus this
is the independent side.

## 10. Streets and place names (for local landing page copy)

```
[out:json][timeout:120];
way["highway"]["name"](BBOX);
out tags 500;
```

## 11. Administrative boundary of a place (polygon for a map asset)

```
[out:json][timeout:120];
relation["boundary"="administrative"]["wikidata"="Q597"];
out geom;
```

## 12. Everything mapped around a landmark (raw material for a map)

```
[out:json][timeout:180];
nwr(around:500,41.1415,-8.6100)["name"];
out center tags 300;
```

## Output modes

- Add `--format csv` for spreadsheets and tag counting.
- Add `--format geojson` for anything that renders a map.
- Add `--format count` to get only the number, use it for the headline figure
  and only fetch full rows when the number justifies it.
- `out count;` inside the query and `--format count` measure the same thing at
  different cost: `out count;` never ships the elements, so it is the cheaper
  one for large areas.
