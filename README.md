# Freight operations dashboard

I built this to turn a bulk-freight fleet's daily spreadsheets into decisions: which trucks sit idle and why, which lanes run late, what fuel costs per kilometre and per tonne, and how much the business leans on its largest customer.

**Every operator, client, vehicle and figure in this copy is invented.** "EastFreight Logistics" does not exist. Town names and coordinates are real geography; nothing else is.

## What's in it

| Page | Question it answers |
|---|---|
| Home, Board one-pager | How is the fleet doing, and what needs attention first? |
| Unit economics | What does a kilometre, a tonne and a trip cost in fuel? |
| Fleet and loading, Plant loading | Where is every truck, and what loaded today? |
| Customers and accounts | Who does the volume ride on? |
| Fuel report | Which pumps and which trucks drive the fuel bill? |
| Vehicle compliance | Which documents expire next? |
| Use-case library | 14 logistics problems, from input to method |

## Run it

Needs Python 3.11 or newer.

```bash
./run.sh
```

It installs what it needs and opens at http://localhost:8501. On Windows use `run.ps1`.

## How it's built

Python and Streamlit, with OR-Tools, PuLP and SciPy behind eight optimisation models. To rebuild the invented data:

```bash
python -m data.demo_generator
python -m data.generator
```

## Limits

- The data is simulated, so treat every result as an illustration of the method, not a finding.
- There is no freight rate card, so the dashboard shows cost and not margin.
- On this data two of the models, load packing and return loads, find no saving.

## Licence

The code is under the [MIT licence](LICENSE). The road shapes on the maps (`route_geometries.json`) come from OpenStreetMap contributors, via OSRM, and stay under the [Open Database Licence](https://www.openstreetmap.org/copyright).
