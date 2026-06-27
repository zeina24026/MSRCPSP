from msrcp_parser import parse_msrcp

instance = parse_msrcp('instances/MSLIB4/MSLIB_Set4_1.msrcp')
print('Activities:', len(instance['activities']))
for i in range(min(10, len(instance['activities']))):
    act = instance['activities'].get(str(i))
    if act:
        print(f"Activity {i}: duration={act.get('duration')}, preds={act.get('predecessors')}")
