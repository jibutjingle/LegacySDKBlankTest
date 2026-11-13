using UnityEngine;
using UnityEngine.Playables;

[DisallowMultipleComponent]
public class LeverTimelineTrigger : MonoBehaviour
{
    [SerializeField] private Transform lever;

    [SerializeField] private PlayableDirector director;

    [Range(0.1f, 180f)]
    [SerializeField] private float triggerAngle = 45f;

    private Quaternion restingRotation;
    private bool hasTriggered;

    private void Awake()
    {
        if (lever == null)
            lever = transform;

        CalibrateRestingPose();

        if (director == null)
            Debug.LogWarning("Assign a Playable Director to the Lever Timeline Trigger.", this);
    }

    private void LateUpdate()
    {
        if (hasTriggered || lever == null || director == null)
            return;

        if (Quaternion.Angle(restingRotation, lever.localRotation) >= triggerAngle)
        {
            hasTriggered = true;
            director.Play();
        }
    }

    public void ResetTrigger()
    {
        hasTriggered = false;
    }

    public void CalibrateRestingPose()
    {
        if (lever == null)
            lever = transform;

        restingRotation = lever.localRotation;
        hasTriggered = false;
    }
}
