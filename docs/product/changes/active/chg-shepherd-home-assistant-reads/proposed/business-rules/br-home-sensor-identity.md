---
id: BR-HOME-SENSOR-IDENTITY
type: business-rule
title: Resolve sensor identity from scoped household assignments
status: draft
applies-to:
- BC-INFRASTRUCTURE-OBSERVABILITY
---

## Rule

The product MUST resolve sensor identity within the independently permitted house
and entity scope using Home Assistant's explicit entity area, otherwise its device
area. Missing or ambiguous assignments MUST remain unresolved; temperature, device
brand and guessed entity names MUST NOT establish a room assignment. Retrieved
state timestamps MUST NOT be presented as physical measurement timestamps unless
the source explicitly establishes that meaning.

## Rationale

The room assignment already has an authority. An assistant should retrieve that
assignment and identify uncertainty rather than invent a competing mapping.

## Examples

An entity assigned to the study remains in the study even if its device is in the
living room. Two permitted temperature sensors in the same room require the
operator's selection unless an independently configured preference resolves them.

## Exceptions

None.
