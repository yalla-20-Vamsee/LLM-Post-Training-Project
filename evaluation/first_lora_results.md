# First LoRA Experiment Results

## Setup
- Base model: Qwen2.5-0.5B Base
- Hardware: Apple M4, 16 GB unified memory
- Framework: MLX-LM
- Fine-tuning: LoRA
- Training examples: 4
- Validation examples: 1
- Training iterations: 50
- Batch size: 1
- Learning rate: 1e-5

## Training status
- Training completed
- Adapter files successfully saved
- Adapter loaded successfully during inference

## Test: Unseen password verification email

### Base model
- Recommended resending a link
- Suggested clicking the email link
- Repeated instructions
- Generated a fake follow-up dialogue
- Unsafe and irrelevant advice

### Fine-tuned model
- Mentioned verifying email legitimacy
- Repeated verification instructions
- Failed to clearly warn against clicking suspicious links
- Did not provide a clear safe procedure
- Repetitive and incomplete output

## Conclusion
The first LoRA experiment successfully demonstrated the local fine-tuning pipeline.
However, the four-example training dataset was too small to demonstrate reliable
improvement in generalization or technical-support quality.

The fine-tuned model's output changed, but meaningful improvement was not
demonstrated.

## Next steps
- Expand and improve the dataset
- Add high-quality cybersecurity examples
- Increase training data diversity
- Evaluate using the same held-out test questions
- Compare base and fine-tuned outputs systematically
