from llm_sdk import Small_LLM_Model

model = Small_LLM_Model()
sys_prompt = "2 + 2"
while True:
    encoded = model.encode(sys_prompt)
    list_form = encoded.tolist()[0]
    res = model.get_logits_from_input_ids(list_form)
    next_logit = res.index(max(res))
    decoded = model.decode(next_logit)
    sys_prompt += decoded
    print(sys_prompt)
